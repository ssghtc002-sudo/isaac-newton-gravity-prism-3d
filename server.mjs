import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { execFile } from "node:child_process";
import { fileURLToPath } from "node:url";
import {
  DEFAULT_GITHUB_REF,
  DEFAULT_GITHUB_REPO,
  WORKFLOW_FILE,
  buildReleaseLinks,
  buildWorkflowDispatchPayload,
  resolveSafeEpisodeDir,
  summarizeWorkflowRun,
  validateGithubRef,
  validateGithubRepo,
  validateModalEpisode,
} from "./lib/modalRenderApi.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT || 3000);
const EPISODES_DIR = path.join(__dirname, "episodes");
const ROADMAP_PATH = path.join(__dirname, "VIRAL_SHORTS_ROADMAP.md");
const MAX_BODY_BYTES = 8192;

function getRenderEnv() {
  const token = String(process.env.GITHUB_TOKEN || process.env.GH_TOKEN || "").trim();
  let repo = DEFAULT_GITHUB_REPO;
  let ref = DEFAULT_GITHUB_REF;
  try {
    repo = validateGithubRepo(process.env.GITHUB_REPO || DEFAULT_GITHUB_REPO);
  } catch {
    repo = DEFAULT_GITHUB_REPO;
  }
  try {
    ref = validateGithubRef(process.env.GITHUB_REF || DEFAULT_GITHUB_REF);
  } catch {
    ref = DEFAULT_GITHUB_REF;
  }
  return { configured: token.length > 0, token, repo, ref };
}

function readJsonBody(req) {
  if (req.body && typeof req.body === "object" && !Buffer.isBuffer(req.body)) {
    return Promise.resolve(req.body);
  }
  if (typeof req.body === "string") {
    try {
      return Promise.resolve(req.body.trim() ? JSON.parse(req.body) : {});
    } catch {
      return Promise.reject(new Error("Invalid JSON request body."));
    }
  }
  return new Promise((resolve, reject) => {
    let bytes = 0;
    const chunks = [];
    req.on("data", (chunk) => {
      bytes += chunk.length;
      if (bytes > MAX_BODY_BYTES) {
        reject(new Error("Request payload too large."));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      try {
        const raw = Buffer.concat(chunks).toString("utf8").trim();
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        reject(new Error("Invalid JSON request body."));
      }
    });
    req.on("error", () => reject(new Error("Failed to read request body.")));
  });
}

async function githubFetch(apiPath, { method = "GET", token, body = null } = {}) {
  const headers = {
    Accept: "application/vnd.github+json",
    "User-Agent": "science-shorts-studio-dev-server",
    "X-GitHub-Api-Version": "2022-11-28",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }
  const url = `https://api.github.com${apiPath}`;
  const resp = await fetch(url, {
    method,
    headers,
    body: body !== null ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(15000),
  });
  return resp;
}

function safeReadJson(filePath) {
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch {
    return null;
  }
}

function safeReadText(filePath) {
  try {
    return fs.readFileSync(filePath, "utf8");
  } catch {
    return "";
  }
}

function listEpisodes() {
  if (!fs.existsSync(EPISODES_DIR)) return [];
  const entries = fs.readdirSync(EPISODES_DIR, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
    .sort();

  const episodes = [];
  for (const slug of entries) {
    const epDir = path.join(EPISODES_DIR, slug);
    const timeline = safeReadJson(path.join(epDir, "config", "timeline.json"));
    const srcDir = path.join(epDir, "src");
    const audioDir = path.join(epDir, "audio");
    const srcFiles = fs.existsSync(srcDir)
      ? fs.readdirSync(srcDir).filter((f) => f.endsWith(".py")).sort()
      : [];
    const audioFiles = fs.existsSync(audioDir)
      ? fs.readdirSync(audioDir).filter((f) => f.endsWith(".py")).sort()
      : [];

    const masterWavPath = path.join(epDir, "audio", "output", "master_audio.wav");
    const hasMasterWav = fs.existsSync(masterWavPath) && fs.statSync(masterWavPath).size > 100000;
    const hasSubtitles = fs.existsSync(path.join(epDir, "subtitles", "subtitles.ass"));
    const hasModal = fs.existsSync(path.join(epDir, "render_on_modal.py"));
    const hasVerifyFraming = fs.existsSync(path.join(srcDir, "verify_framing.py"));
    const hasLabelsQa = fs.existsSync(path.join(srcDir, "labels_3d.py"));

    const narrationLines = timeline?.narration_lines || timeline?.dialogue || [];
    const wordCount = narrationLines.reduce(
      (sum, ln) => sum + String(ln.text || "").trim().split(/\s+/).filter(Boolean).length,
      0
    );

    const rawRes = timeline?.resolution;
    const resolution = Array.isArray(rawRes)
      ? rawRes
      : (Array.isArray(rawRes?.native) ? rawRes.native : [1080, 1920]);
    const fps = timeline?.fps ?? 60;
    const beats = (timeline?.beats || []).map((b) => ({
      ...b,
      startFrame: b.startFrame ?? b.f0 ?? "—",
      endFrame: b.endFrame ?? b.f1 ?? "—",
      start: b.start ?? b.t0 ?? 0,
      end: b.end ?? b.t1 ?? 0,
    }));
    const sfxCues = Array.isArray(timeline?.sfx_cues) && timeline.sfx_cues.length
      ? timeline.sfx_cues
      : Object.entries(timeline?.events || {})
          .map(([ev, frame]) => ({
            ev,
            beat: beats.find((b) => Number(frame) >= Number(b.startFrame) && Number(frame) <= Number(b.endFrame))?.id || "—",
            type: ev.replace(/_/g, " "),
            frame: Number(frame),
            t: Number(frame) / Number(fps || 60),
          }))
          .sort((a, b) => a.frame - b.frame);

    episodes.push({
      slug,
      title: timeline?.title || slug.replace(/-/g, " "),
      duration: timeline?.duration ?? timeline?.durationSeconds ?? 30.0,
      fps,
      totalFrames: timeline?.totalFrames ?? 1800,
      resolution,
      beats,
      narrationLines,
      sfxCues,
      wordCount,
      srcFiles,
      audioFiles,
      readiness: {
        masterWav: hasMasterWav,
        subtitles: hasSubtitles,
        modalScript: hasModal,
        verifyFraming: hasVerifyFraming,
        labelsQa: hasLabelsQa,
      },
      renderCommand: `gh workflow run render-episode-4k.yml -f episode=${slug} -f workers=10 -f samples=16 -f upscale_4k=true`,
      renderDraftCommand: `gh workflow run render-episode-4k.yml -f episode=${slug} -f workers=10 -f draft_preview=true`,
      audioCommand: `python3 episodes/${slug}/audio/generate_audio.py --rebuild-all`,
    });
  }
  return episodes;
}

function parseRoadmap() {
  const md = safeReadText(ROADMAP_PATH);
  const rows = [];
  for (const line of md.split(/\r?\n/)) {
    const m = line.match(/^\|\s*(\d+)\s*\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$/);
    if (m) {
      const rawStatus = m[4].trim();
      let state = "Planned";
      if (rawStatus.includes("4K") || rawStatus.includes("✅")) state = "Shipped 4K";
      else if (rawStatus.includes("IN PROGRESS") || rawStatus.includes("🟡")) state = "In Progress";
      rows.push({
        index: Number(m[1]),
        slug: m[2].trim(),
        title: m[3].trim(),
        statusText: rawStatus.replace(/[✅🟡⬜]/g, "").trim(),
        state,
      });
    }
  }
  return rows;
}

function runPythonScript(scriptPath) {
  return new Promise((resolve) => {
    execFile("python3", [scriptPath], { cwd: __dirname, timeout: 15000 }, (err, stdout, stderr) => {
      if (err && err.code === "ENOENT") {
        resolve({
          ok: false,
          stdout: "",
          stderr: "Python3 QA runner is available in local/dev environments; use the 720p Draft or 4K 60fps Modal cloud render buttons on Vercel.",
        });
        return;
      }
      resolve({
        ok: !err,
        stdout: (stdout || "").trim(),
        stderr: (stderr || "").trim(),
      });
    });
  });
}

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(body);
}

const INDEX_HTML = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0f17" />
  <title>3D Science Shorts Studio — Blender 5.3.0 &amp; Modal 4K Pipeline</title>
  <meta name="description" content="Production console for 3D Science &amp; Action YouTube Shorts (60 fps, True 4K, Blender 5.3.0 Cycles OPTIX)." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #0b0f17;
      --surface: #111827;
      --surface-alt: #161f31;
      --border: rgba(148, 163, 184, 0.16);
      --border-strong: rgba(148, 163, 184, 0.28);
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --accent: #38bdf8;
      --accent-ink: #082f49;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 14px;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }
    .mono { font-family: "JetBrains Mono", ui-monospace, monospace; font-variant-numeric: tabular-nums; }
    .tabular { font-variant-numeric: tabular-nums; }

    .layout {
      display: grid;
      grid-template-columns: 268px minmax(0, 1fr);
      min-height: 100vh;
    }

    .sidebar {
      background: var(--surface);
      border-right: 1px solid var(--border);
      padding: 24px 16px;
      display: flex;
      flex-direction: column;
      gap: 24px;
    }
    .brand {
      padding: 0 8px;
      font-size: 16px;
      font-weight: 700;
      letter-spacing: -0.01em;
      color: var(--text);
      white-space: nowrap;
    }
    .nav-group-label {
      padding: 0 8px 8px;
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
    }
    .nav-list {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .nav-btn {
      width: 100%;
      text-align: left;
      background: transparent;
      border: 1px solid transparent;
      border-radius: 8px;
      padding: 10px 12px;
      color: var(--text-muted);
      font: inherit;
      font-weight: 500;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      transition: background 150ms ease, color 150ms ease, border-color 150ms ease;
    }
    .nav-btn:hover {
      background: rgba(148, 163, 184, 0.08);
      color: var(--text);
    }
    .nav-btn.active {
      background: var(--surface-alt);
      border-color: var(--border-strong);
      color: var(--text);
      font-weight: 600;
    }
    .nav-btn .ep-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .nav-btn .ep-fps {
      font-size: 12px;
      color: var(--text-muted);
      flex-shrink: 0;
    }

    .main-col {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }

    .topbar {
      height: 64px;
      padding: 0 32px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 32px;
      background: var(--bg);
    }
    .breadcrumb {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      color: var(--text-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .breadcrumb strong {
      color: var(--text);
      font-weight: 600;
    }
    .top-actions {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-shrink: 0;
    }
    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      height: 38px;
      padding: 0 16px;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      line-height: 1;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
      transition: background 150ms ease, border-color 150ms ease, transform 150ms ease;
    }
    .btn:hover { background: var(--surface-alt); border-color: rgba(148, 163, 184, 0.45); }
    .btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .btn:disabled { opacity: 0.55; cursor: not-allowed; }
    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: var(--accent-ink);
    }
    .btn-primary:hover { background: #7dd3fc; border-color: #7dd3fc; }
    .btn-draft {
      background: rgba(245, 158, 11, 0.14);
      border-color: rgba(245, 158, 11, 0.45);
      color: #fde68a;
    }
    .btn-draft:hover { background: rgba(245, 158, 11, 0.24); border-color: rgba(245, 158, 11, 0.7); }
    .btn-4k {
      background: rgba(34, 197, 94, 0.16);
      border-color: rgba(34, 197, 94, 0.5);
      color: #bbf7d0;
    }
    .btn-4k:hover { background: rgba(34, 197, 94, 0.28); border-color: rgba(34, 197, 94, 0.75); }

    .render-bar {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .render-bar-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 14px;
    }
    .render-bar-title {
      font-size: 15px;
      font-weight: 600;
      margin: 0 0 2px;
    }
    .render-bar-sub {
      font-size: 12.5px;
      color: var(--text-muted);
    }
    .render-btn-row {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }
    .render-notice {
      padding: 12px 14px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      font-size: 13px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .render-notice.ok { border-color: rgba(34, 197, 94, 0.45); }
    .render-notice.warn { border-color: rgba(245, 158, 11, 0.45); }
    .render-notice.err { border-color: rgba(239, 68, 68, 0.45); }
    .link-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 14px;
      font-size: 12.5px;
    }
    a.studio-link {
      color: var(--accent);
      text-decoration: none;
      font-weight: 600;
    }
    a.studio-link:hover { text-decoration: underline; }
    .runs-list {
      display: flex;
      flex-direction: column;
      gap: 6px;
      border-top: 1px solid var(--border);
      padding-top: 10px;
      font-size: 12.5px;
    }
    .run-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .content {
      padding: 32px;
      max-width: 1220px;
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: 32px;
    }

    .hero-head h1 {
      margin: 0 0 8px;
      font-size: clamp(1.5rem, 2.2vw, 2.1rem);
      line-height: 1.2;
      font-weight: 700;
      letter-spacing: -0.02em;
      text-wrap: balance;
    }
    .meta-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      color: var(--text-muted);
    }

    .metrics-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface);
      overflow: hidden;
    }
    .metric-cell {
      padding: 18px 20px;
      border-right: 1px solid var(--border);
    }
    .metric-cell:last-child { border-right: none; }
    .metric-label {
      font-size: 12px;
      color: var(--text-muted);
      margin-bottom: 6px;
    }
    .metric-val {
      font-size: 20px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }
    .metric-sub {
      margin-top: 4px;
      font-size: 12px;
      color: var(--text-muted);
    }

    .section-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 14px;
    }
    .section-head h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .tabs {
      display: inline-flex;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 4px;
      gap: 4px;
    }
    .tab-btn {
      height: 32px;
      padding: 0 14px;
      border: none;
      border-radius: 6px;
      background: transparent;
      color: var(--text-muted);
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      transition: background 150ms ease, color 150ms ease;
    }
    .tab-btn.active {
      background: var(--surface-alt);
      color: var(--text);
    }

    .panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
    }
    .table-wrap {
      width: 100%;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
    }
    table {
      width: 100%;
      border-collapse: collapse;
    }
    th, td {
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: top;
    }
    tr:last-child td { border-bottom: none; }
    th {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      background: rgba(15, 23, 42, 0.45);
    }
    td.num, th.num { text-align: right; white-space: nowrap; }
    tbody tr:hover { background: rgba(148, 163, 184, 0.04); }

    .status-ok { color: var(--green); font-weight: 600; }
    .status-warn { color: var(--amber); font-weight: 600; }
    .status-err { color: var(--red); font-weight: 600; }

    .cmd-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 20px;
    }
    .cmd-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .cmd-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .cmd-title { font-weight: 600; font-size: 14px; }
    pre.code {
      margin: 0;
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--bg);
      border: 1px solid var(--border);
      font-size: 12.5px;
      line-height: 1.5;
      color: #cbd5e1;
      overflow-x: auto;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .qa-out {
      padding: 16px 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    .search-input {
      height: 36px;
      width: 260px;
      padding: 0 12px;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      font: inherit;
      font-size: 13px;
    }
    .search-input:focus { outline: 2px solid var(--accent); outline-offset: 1px; }

    .mobile-menu-btn,
    .drawer-close-btn,
    .drawer-backdrop {
      display: none;
    }
    .sidebar-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .topbar-left {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      flex: 1;
    }
    .mobile-qa-btn {
      display: none;
    }

    @media (max-width: 980px) {
      html, body {
        overflow-x: clip;
        -webkit-tap-highlight-color: transparent;
      }
      .layout {
        grid-template-columns: 1fr;
      }
      .sidebar {
        position: fixed;
        top: 0;
        left: 0;
        bottom: 0;
        width: min(300px, 84vw);
        z-index: 60;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        padding: max(20px, env(safe-area-inset-top)) 16px max(24px, env(safe-area-inset-bottom));
        transform: translateX(-105%);
        transition: transform 200ms ease;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
      }
      body.drawer-open {
        overflow: hidden;
      }
      body.drawer-open .sidebar {
        transform: translateX(0);
      }
      .drawer-backdrop {
        position: fixed;
        inset: 0;
        z-index: 50;
        background: rgba(2, 6, 23, 0.72);
        backdrop-filter: blur(2px);
      }
      body.drawer-open .drawer-backdrop {
        display: block;
      }
      .mobile-menu-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        height: 38px;
        padding: 0 12px;
        border-radius: 8px;
        border: 1px solid var(--border-strong);
        background: var(--surface);
        color: var(--text);
        font: inherit;
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        flex-shrink: 0;
      }
      .drawer-close-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 36px;
        height: 36px;
        border-radius: 8px;
        border: 1px solid var(--border-strong);
        background: var(--surface-alt);
        color: var(--text);
        font-size: 18px;
        line-height: 1;
        cursor: pointer;
        flex-shrink: 0;
      }
      .nav-btn {
        min-height: 44px;
        padding: 10px 12px;
      }
      .topbar {
        position: sticky;
        top: 0;
        z-index: 30;
        height: auto;
        min-height: 58px;
        padding: max(10px, env(safe-area-inset-top)) 14px 10px;
        gap: 10px;
        background: rgba(11, 15, 23, 0.92);
        backdrop-filter: blur(12px);
      }
      .top-actions {
        display: none;
      }
      .mobile-qa-btn {
        display: inline-flex;
      }
      .content {
        padding: 18px 14px max(28px, env(safe-area-inset-bottom));
        gap: 20px;
      }
      .hero-head h1 {
        font-size: 1.45rem;
        line-height: 1.24;
      }
      .meta-row {
        gap: 6px 8px;
        font-size: 12.5px;
      }
      .metrics-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .metric-cell {
        padding: 14px;
        border-bottom: 1px solid var(--border);
      }
      .metric-cell:nth-child(2n) {
        border-right: none;
      }
      .metric-cell:nth-last-child(-n+2) {
        border-bottom: none;
      }
      .metric-val {
        font-size: 18px;
      }
      .render-bar {
        padding: 16px 14px;
      }
      .render-bar-top {
        flex-direction: column;
        align-items: stretch;
        gap: 12px;
      }
      .render-btn-row {
        display: grid;
        grid-template-columns: 1fr;
        gap: 10px;
        width: 100%;
      }
      .render-btn-row .btn {
        width: 100%;
        min-height: 46px;
        font-size: 14px;
      }
      .link-row {
        gap: 10px 14px;
      }
      a.studio-link {
        display: inline-flex;
        align-items: center;
        min-height: 34px;
      }
      .section-head {
        flex-direction: column;
        align-items: stretch;
        gap: 10px;
      }
      .tabs {
        display: flex;
        width: 100%;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }
      .tab-btn {
        flex: 1 0 auto;
        min-height: 38px;
      }
      .search-input {
        width: 100%;
        height: 44px;
        font-size: 16px;
      }
      .table-wrap table {
        min-width: 540px;
      }
      th, td {
        padding: 10px 12px;
        font-size: 13px;
      }
      .cmd-grid {
        grid-template-columns: 1fr;
        gap: 14px;
      }
      .cmd-box {
        padding: 14px;
      }
      .cmd-top {
        flex-wrap: wrap;
      }
      .cmd-top .btn {
        min-height: 38px;
      }
    }
  </style>
</head>
<body>
  <div id="drawer-backdrop" class="drawer-backdrop" aria-hidden="true"></div>
  <div class="layout">
    <aside class="sidebar" aria-label="Studio Navigation">
      <div class="sidebar-head">
        <div class="brand">Science Shorts Studio</div>
        <button id="btn-close-drawer" class="drawer-close-btn" type="button" aria-label="Close menu">×</button>
      </div>
      <div>
        <div class="nav-group-label">Episodes</div>
        <div id="episode-nav" class="nav-list"></div>
      </div>
      <div>
        <div class="nav-group-label">Planning</div>
        <div class="nav-list">
          <button id="nav-roadmap" class="nav-btn" type="button">
            <span class="ep-name">30-Episode Roadmap</span>
            <span id="roadmap-count" class="ep-fps mono">30</span>
          </button>
        </div>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div class="topbar-left">
          <button id="btn-menu" class="mobile-menu-btn" type="button" aria-label="Open episodes menu">☰ Episodes</button>
          <div id="breadcrumb" class="breadcrumb">Studio / <strong>Loading...</strong></div>
        </div>
        <div class="top-actions">
          <button id="btn-render-720" class="btn btn-draft" type="button">Render 720p Draft</button>
          <button id="btn-render-4k" class="btn btn-4k" type="button">Render 4K 60fps</button>
          <button id="btn-run-qa" class="btn btn-primary" type="button">Run Framing &amp; Label QA</button>
        </div>
      </header>

      <main id="main-content" class="content">
        <div>Loading studio workspace...</div>
      </main>
    </div>
  </div>

  <script>
    const state = {
      episodes: [],
      roadmap: [],
      renderConfig: { configured: false, repo: "", ref: "main" },
      view: "episode",
      selectedSlug: "knuckle-crack",
      subTab: "beats",
      roadmapFilter: "all",
      roadmapQuery: "",
      qaBySlug: {},
      qaLoading: false,
      renderLoadingPreset: "",
      renderFeedbackBySlug: {},
      renderStatusBySlug: {},
      renderStatusLoading: false,
      copiedKey: "",
    };
    let statusPollTimer = null;

    function esc(str) {
      return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function safeHref(url) {
      const s = String(url || "");
      return s.startsWith("https://github.com/") ? s : "";
    }

    async function loadStudio() {
      const [epRes, rmRes, cfgRes] = await Promise.all([
        fetch("/api/episodes").then((r) => r.json()),
        fetch("/api/roadmap").then((r) => r.json()),
        fetch("/api/render/config").then((r) => r.json()).catch(() => ({ configured: false })),
      ]);
      state.episodes = epRes.episodes || [];
      state.roadmap = rmRes.roadmap || [];
      state.renderConfig = cfgRes || { configured: false };
      if (!state.episodes.some((e) => e.slug === state.selectedSlug) && state.episodes.length) {
        state.selectedSlug = state.episodes[0].slug;
      }
      document.getElementById("roadmap-count").textContent = String(state.roadmap.length);
      render();
      refreshRenderStatus(false);
    }

    async function triggerCloudRender(preset) {
      const ep = state.episodes.find((e) => e.slug === state.selectedSlug);
      if (!ep || !ep.readiness.modalScript || state.renderLoadingPreset) return;
      state.renderLoadingPreset = preset;
      render();
      try {
        const res = await fetch("/api/render/dispatch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            episode: ep.slug,
            preset,
            workers: 10,
            samples: preset === "720p" ? 8 : 16,
          }),
        });
        const data = await res.json();
        state.renderFeedbackBySlug[ep.slug] = {
          ok: res.ok && Boolean(data.ok),
          needsConfig: Boolean(data.needsConfig),
          preset,
          message: data.message || data.error || (res.ok ? "Render dispatched to Modal.com." : "Failed to dispatch render."),
          links: data.links || null,
          at: new Date().toLocaleTimeString(),
        };
        if (res.ok && data.ok) {
          setTimeout(() => refreshRenderStatus(true), 2500);
        }
      } catch (err) {
        state.renderFeedbackBySlug[ep.slug] = {
          ok: false,
          preset,
          message: "Network error while triggering Modal render: " + String(err),
          at: new Date().toLocaleTimeString(),
        };
      } finally {
        state.renderLoadingPreset = "";
        render();
      }
    }

    async function refreshRenderStatus(schedulePoll) {
      const ep = state.episodes.find((e) => e.slug === state.selectedSlug);
      if (!ep || !ep.readiness.modalScript || state.renderStatusLoading) return;
      state.renderStatusLoading = true;
      try {
        const res = await fetch("/api/render/status?episode=" + encodeURIComponent(ep.slug));
        const data = await res.json();
        state.renderStatusBySlug[ep.slug] = data;
        const hasActive = (data.runs || []).some((r) => r.status === "queued" || r.status === "in_progress");
        if (statusPollTimer) {
          clearTimeout(statusPollTimer);
          statusPollTimer = null;
        }
        if (schedulePoll && hasActive) {
          statusPollTimer = setTimeout(() => refreshRenderStatus(true), 12000);
        }
      } catch {
        // Keep last status quietly
      } finally {
        state.renderStatusLoading = false;
        render();
      }
    }

    async function runQaForCurrent() {
      const ep = state.episodes.find((e) => e.slug === state.selectedSlug);
      if (!ep || state.qaLoading) return;
      state.qaLoading = true;
      render();
      try {
        const res = await fetch("/api/qa?episode=" + encodeURIComponent(ep.slug));
        state.qaBySlug[ep.slug] = await res.json();
      } catch (err) {
        state.qaBySlug[ep.slug] = { error: String(err) };
      } finally {
        state.qaLoading = false;
        render();
      }
    }

    async function copyCommand(key, text) {
      try {
        await navigator.clipboard.writeText(text);
        state.copiedKey = key;
        render();
        setTimeout(() => {
          if (state.copiedKey === key) {
            state.copiedKey = "";
            render();
          }
        }, 1600);
      } catch {
        // Fallback ignored cleanly
      }
    }

    function renderSidebar() {
      const nav = document.getElementById("episode-nav");
      nav.innerHTML = state.episodes.map((ep) => {
        const active = state.view === "episode" && state.selectedSlug === ep.slug ? "active" : "";
        return '<button class="nav-btn ' + active + '" type="button" data-slug="' + esc(ep.slug) + '">' +
          '<span class="ep-name">' + esc(ep.slug) + '</span>' +
          '<span class="ep-fps mono">' + esc(ep.fps) + ' fps</span>' +
          '</button>';
      }).join("");

      nav.querySelectorAll("button[data-slug]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.view = "episode";
          state.selectedSlug = btn.dataset.slug;
          closeDrawer();
          render();
          refreshRenderStatus(false);
        });
      });

      const rmBtn = document.getElementById("nav-roadmap");
      rmBtn.classList.toggle("active", state.view === "roadmap");
    }

    function renderCloudRenderPanel(ep) {
      if (!ep.readiness.modalScript) return "";
      const fb = state.renderFeedbackBySlug[ep.slug];
      const st = state.renderStatusBySlug[ep.slug];
      const links = (fb && fb.links) || (st && st.links) || null;
      const busy = Boolean(state.renderLoadingPreset);
      const runs = (st && st.runs) ? st.runs.slice(0, 3) : [];

      let noticeHtml = "";
      if (fb) {
        const cls = fb.ok ? "ok" : (fb.needsConfig ? "warn" : "err");
        const statusCls = fb.ok ? "status-ok" : (fb.needsConfig ? "status-warn" : "status-err");
        noticeHtml =
          '<div class="render-notice ' + cls + '">' +
            '<div><span class="' + statusCls + '">' + esc(fb.ok ? "Modal Render Dispatched" : (fb.needsConfig ? "Server Token Needed" : "Dispatch Failed")) + '</span>' +
            ' <span class="mono" style="color:var(--text-muted)">(' + esc(fb.at || "") + ')</span> — ' + esc(fb.message) + '</div>' +
          '</div>';
      } else if (!state.renderConfig.configured) {
        noticeHtml =
          '<div class="render-notice warn">' +
            '<div><span class="status-warn">Setup Note:</span> Add <span class="mono">GITHUB_TOKEN</span> (Fine-Grained PAT with Actions: Read &amp; Write) in AI Studio Secrets so 1-click buttons dispatch directly to Modal.com via GitHub Actions.</div>' +
          '</div>';
      }

      let linksHtml = "";
      if (links) {
        const actionsHref = safeHref(links.actionsUrl);
        const draftHref = safeHref(links.draftReleaseUrl);
        const fourKHref = safeHref(links.fourKReleaseUrl);
        linksHtml = '<div class="link-row">' +
          (actionsHref ? '<a class="studio-link" href="' + esc(actionsHref) + '" target="_blank" rel="noopener noreferrer">Open GitHub Actions Queue ↗</a>' : '') +
          (draftHref ? '<a class="studio-link" href="' + esc(draftHref) + '" target="_blank" rel="noopener noreferrer">Download 720p Draft MP4 ↗</a>' : '') +
          (fourKHref ? '<a class="studio-link" href="' + esc(fourKHref) + '" target="_blank" rel="noopener noreferrer">Download 4K 60fps MP4 ↗</a>' : '') +
        '</div>';
      }

      let runsHtml = "";
      if (runs.length) {
        runsHtml = '<div class="runs-list">' +
          '<div style="color:var(--text-muted);font-weight:600">Recent Modal Workflow Runs</div>' +
          runs.map((r) => {
            const stateLabel = r.status === "completed" ? (r.conclusion || "completed") : r.status;
            const cls = stateLabel === "success" ? "status-ok" : ((stateLabel === "failure" || stateLabel === "cancelled") ? "status-err" : "status-warn");
            const href = safeHref(r.htmlUrl);
            return '<div class="run-row">' +
              '<div><span class="mono">#' + esc(r.runNumber) + '</span> · ' + esc(r.displayTitle) + '</div>' +
              '<div class="link-row">' +
                '<span class="' + cls + '">' + esc(stateLabel) + '</span>' +
                (href ? '<a class="studio-link" href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">View Run ↗</a>' : '') +
              '</div>' +
            '</div>';
          }).join("") +
        '</div>';
      }

      return '<section class="render-bar" aria-label="Modal.com Cloud GPU Render">' +
        '<div class="render-bar-top">' +
          '<div>' +
            '<div class="render-bar-title">Modal.com 10-GPU Cloud Render</div>' +
            '<div class="render-bar-sub">Launches <span class="mono">episodes/' + esc(ep.slug) + '/render_on_modal.py</span> on 10 parallel GPUs (Blender 5.3.0 Cycles OPTIX) and publishes direct mobile MP4 downloads.</div>' +
          '</div>' +
          '<div class="render-btn-row">' +
            '<button id="panel-render-720" class="btn btn-draft" type="button" ' + (busy ? 'disabled' : '') + '>' +
              (state.renderLoadingPreset === "720p" ? "Starting 720p..." : "Render 720p Draft (30 fps)") +
            '</button>' +
            '<button id="panel-render-4k" class="btn btn-4k" type="button" ' + (busy ? 'disabled' : '') + '>' +
              (state.renderLoadingPreset === "4k" ? "Starting 4K..." : "Render 4K 60fps (2160×3840)") +
            '</button>' +
            '<button id="panel-refresh-status" class="btn" type="button" ' + (state.renderStatusLoading ? 'disabled' : '') + '>' +
              (state.renderStatusLoading ? "Checking..." : "Refresh Runs") +
            '</button>' +
            (ep.readiness.verifyFraming
              ? '<button id="panel-run-qa" class="btn btn-primary mobile-qa-btn" type="button" ' + (state.qaLoading ? 'disabled' : '') + '>' +
                  (state.qaLoading ? "Running QA..." : "Run Framing & Label QA") +
                '</button>'
              : '') +
          '</div>' +
        '</div>' +
        noticeHtml +
        linksHtml +
        runsHtml +
      '</section>';
    }

    function renderEpisodeView() {
      const ep = state.episodes.find((e) => e.slug === state.selectedSlug);
      const main = document.getElementById("main-content");
      const bc = document.getElementById("breadcrumb");
      const qaBtn = document.getElementById("btn-run-qa");
      const btn720 = document.getElementById("btn-render-720");
      const btn4k = document.getElementById("btn-render-4k");

      if (!ep) {
        bc.innerHTML = "Studio / <strong>No episodes found</strong>";
        qaBtn.style.display = "none";
        btn720.style.display = "none";
        btn4k.style.display = "none";
        main.innerHTML = "<div class='panel qa-out'>No episode folders detected in episodes/.</div>";
        return;
      }

      bc.innerHTML = "Studio / Episodes / <strong>" + esc(ep.slug) + "</strong>";
      qaBtn.style.display = ep.readiness.verifyFraming ? "inline-flex" : "none";
      qaBtn.disabled = state.qaLoading;
      qaBtn.textContent = state.qaLoading ? "Running QA..." : "Run Framing & Label QA";

      const hasModal = Boolean(ep.readiness.modalScript);
      const renderBusy = Boolean(state.renderLoadingPreset);
      btn720.style.display = hasModal ? "inline-flex" : "none";
      btn4k.style.display = hasModal ? "inline-flex" : "none";
      btn720.disabled = renderBusy;
      btn4k.disabled = renderBusy;
      btn720.textContent = state.renderLoadingPreset === "720p" ? "Starting 720p..." : "Render 720p Draft";
      btn4k.textContent = state.renderLoadingPreset === "4k" ? "Starting 4K..." : "Render 4K 60fps";

      const qa = state.qaBySlug[ep.slug];
      const qaHtml = qa ? renderQaPanel(qa) : "";
      const cloudRenderHtml = renderCloudRenderPanel(ep);

      let tabTableHtml = "";
      if (state.subTab === "beats") {
        tabTableHtml = '<div class="panel"><div class="table-wrap"><table><thead><tr>' +
          '<th>Beat</th><th>Scene Action</th><th>3D Callout</th><th class="num">Frames</th><th class="num">Time</th>' +
          '</tr></thead><tbody>' +
          (ep.beats.length ? ep.beats.map((b) =>
            '<tr>' +
              '<td class="mono">' + esc(b.id) + '</td>' +
              '<td>' + esc(b.name || b.description || "") + '</td>' +
              '<td class="mono">' + esc(b.callout || "—") + '</td>' +
              '<td class="num mono">' + esc(b.startFrame ?? "—") + '..' + esc(b.endFrame ?? "—") + '</td>' +
              '<td class="num mono">' + Number(b.start ?? 0).toFixed(2) + 's – ' + Number(b.end ?? 0).toFixed(2) + 's</td>' +
            '</tr>'
          ).join("") : '<tr><td colspan="5">No beat entries in timeline.json.</td></tr>') +
          '</tbody></table></div></div>';
      } else if (state.subTab === "script") {
        tabTableHtml = '<div class="panel"><div class="table-wrap"><table><thead><tr>' +
          '<th>Line</th><th>Beat</th><th>Narration Copy</th><th class="num">Window</th>' +
          '</tr></thead><tbody>' +
          (ep.narrationLines.length ? ep.narrationLines.map((ln) =>
            '<tr>' +
              '<td class="mono">' + esc(ln.id) + '</td>' +
              '<td class="mono">' + esc(ln.beat || "—") + '</td>' +
              '<td>' + esc(ln.text) + '</td>' +
              '<td class="num mono">' + Number(ln.t0 ?? ln.start ?? 0).toFixed(2) + 's – ' + Number(ln.t1 ?? ln.end ?? 0).toFixed(2) + 's</td>' +
            '</tr>'
          ).join("") : '<tr><td colspan="4">No narration lines in timeline.json.</td></tr>') +
          '</tbody></table></div></div>';
      } else {
        tabTableHtml = '<div class="panel"><div class="table-wrap"><table><thead><tr>' +
          '<th>Event Key</th><th>Beat</th><th>SFX Cue Type</th><th class="num">Frame</th><th class="num">Time</th>' +
          '</tr></thead><tbody>' +
          (ep.sfxCues.length ? ep.sfxCues.map((c) =>
            '<tr>' +
              '<td class="mono">' + esc(c.ev || c.id || "—") + '</td>' +
              '<td class="mono">' + esc(c.beat || "—") + '</td>' +
              '<td>' + esc(c.type || c.desc || "—") + '</td>' +
              '<td class="num mono">' + esc(c.frame ?? "—") + '</td>' +
              '<td class="num mono">' + Number(c.t ?? 0).toFixed(2) + 's</td>' +
            '</tr>'
          ).join("") : '<tr><td colspan="5">No SFX cues listed in timeline.json.</td></tr>') +
          '</tbody></table></div></div>';
      }

      const audioStatus = ep.readiness.masterWav
        ? '<span class="status-ok">Master WAV ready</span>'
        : '<span class="status-warn">Auto-builds on Modal or via CLI</span>';

      main.innerHTML =
        '<section class="hero-head">' +
          '<h1>' + esc(ep.title) + '</h1>' +
          '<div class="meta-row">' +
            '<span class="mono">episodes/' + esc(ep.slug) + '</span>' +
            '<span>·</span>' +
            '<span class="tabular">' + esc(ep.resolution[0]) + '×' + esc(ep.resolution[1]) + ' → 2160×3840 True 4K</span>' +
            '<span>·</span>' +
            '<span class="tabular">' + esc(ep.fps) + ' fps (' + esc(ep.totalFrames) + ' frames)</span>' +
            '<span>·</span>' +
            audioStatus +
          '</div>' +
        '</section>' +

        '<section class="metrics-grid">' +
          '<div class="metric-cell"><div class="metric-label">Duration</div><div class="metric-val mono">' + Number(ep.duration).toFixed(1) + 's</div><div class="metric-sub tabular">' + esc(ep.beats.length) + ' production beats</div></div>' +
          '<div class="metric-cell"><div class="metric-label">Narration Script</div><div class="metric-val mono">' + esc(ep.wordCount) + ' words</div><div class="metric-sub">' + esc(ep.narrationLines.length) + ' timed lines</div></div>' +
          '<div class="metric-cell"><div class="metric-label">Scene Modules</div><div class="metric-val mono">' + esc(ep.srcFiles.length) + ' Python</div><div class="metric-sub">' + esc(ep.audioFiles.length) + ' audio scripts</div></div>' +
          '<div class="metric-cell"><div class="metric-label">Subtitles &amp; Modal</div><div class="metric-val">' + (ep.readiness.subtitles ? "ASS Ready" : "Pending") + '</div><div class="metric-sub">' + (ep.readiness.modalScript ? "Modal 10-GPU configured" : "No Modal script") + '</div></div>' +
        '</section>' +

        cloudRenderHtml +

        qaHtml +

        '<section>' +
          '<div class="section-head">' +
            '<h2>Production Breakdown</h2>' +
            '<div class="tabs" role="tablist">' +
              '<button class="tab-btn ' + (state.subTab === "beats" ? "active" : "") + '" type="button" data-tab="beats">6 Beats</button>' +
              '<button class="tab-btn ' + (state.subTab === "script" ? "active" : "") + '" type="button" data-tab="script">Narration (' + esc(ep.wordCount) + 'w)</button>' +
              '<button class="tab-btn ' + (state.subTab === "sfx" ? "active" : "") + '" type="button" data-tab="sfx">SFX Cues (' + esc(ep.sfxCues.length) + ')</button>' +
            '</div>' +
          '</div>' +
          tabTableHtml +
        '</section>' +

        '<section>' +
          '<div class="section-head"><h2>CLI Render &amp; Audio Commands</h2></div>' +
          '<div class="cmd-grid">' +
            '<div class="cmd-box">' +
              '<div class="cmd-top"><span class="cmd-title">Trigger 10-GPU Modal 4K 60fps Cloud Render</span>' +
              '<button class="btn" type="button" id="copy-render">' + (state.copiedKey === "render" ? "Copied" : "Copy") + '</button></div>' +
              '<pre class="code mono">' + esc(ep.renderCommand) + '</pre>' +
            '</div>' +
            '<div class="cmd-box">' +
              '<div class="cmd-top"><span class="cmd-title">Trigger Budget 720p Draft Preview (~$0.25)</span>' +
              '<button class="btn" type="button" id="copy-draft">' + (state.copiedKey === "draft" ? "Copied" : "Copy") + '</button></div>' +
              '<pre class="code mono">' + esc(ep.renderDraftCommand || ep.audioCommand) + '</pre>' +
            '</div>' +
          '</div>' +
        '</section>';

      main.querySelectorAll("button[data-tab]").forEach((b) => {
        b.addEventListener("click", () => {
          state.subTab = b.dataset.tab;
          render();
        });
      });
      document.getElementById("panel-render-720")?.addEventListener("click", () => triggerCloudRender("720p"));
      document.getElementById("panel-render-4k")?.addEventListener("click", () => triggerCloudRender("4k"));
      document.getElementById("panel-refresh-status")?.addEventListener("click", () => refreshRenderStatus(false));
      document.getElementById("panel-run-qa")?.addEventListener("click", runQaForCurrent);
      document.getElementById("copy-render")?.addEventListener("click", () => copyCommand("render", ep.renderCommand));
      document.getElementById("copy-draft")?.addEventListener("click", () => copyCommand("draft", ep.renderDraftCommand || ep.audioCommand));
    }

    function renderQaPanel(qa) {
      if (qa.error) {
        return '<section class="panel qa-out"><div class="status-err">QA failed: ' + esc(qa.error) + '</div></section>';
      }
      const fOk = qa.framing?.ok;
      const lOk = qa.labels?.ok;
      const fSummary = (qa.framing?.stdout || qa.framing?.stderr || "").split(/\\r?\\n/).slice(-4).join("\\n");
      const lSummary = (qa.labels?.stdout || qa.labels?.stderr || "").split(/\\r?\\n/).slice(0, 10).join("\\n");
      return '<section class="panel qa-out">' +
        '<div class="meta-row">' +
          '<span class="' + (fOk ? "status-ok" : "status-err") + '">Framing QA: ' + (fOk ? "100% Passed" : "Failed") + '</span>' +
          (qa.labels ? '<span>·</span><span class="' + (lOk ? "status-ok" : "status-err") + '">3D Labels NDC/DOF QA: ' + (lOk ? "0 Errors" : "Failed") + '</span>' : '') +
        '</div>' +
        '<pre class="code mono">' + esc(fSummary) + (lSummary ? "\\n\\n" + esc(lSummary) : "") + '</pre>' +
      '</section>';
    }

    function renderRoadmapView() {
      const main = document.getElementById("main-content");
      const bc = document.getElementById("breadcrumb");
      document.getElementById("btn-run-qa").style.display = "none";
      document.getElementById("btn-render-720").style.display = "none";
      document.getElementById("btn-render-4k").style.display = "none";
      bc.innerHTML = "Studio / <strong>30-Episode Viral Shorts Roadmap</strong>";

      const q = state.roadmapQuery.toLowerCase();
      const filtered = state.roadmap.filter((r) => {
        if (state.roadmapFilter !== "all" && r.state !== state.roadmapFilter) return false;
        if (q && !(r.title.toLowerCase().includes(q) || r.slug.toLowerCase().includes(q))) return false;
        return true;
      });

      const shipped = state.roadmap.filter((r) => r.state === "Shipped 4K").length;
      const active = state.roadmap.filter((r) => r.state === "In Progress").length;

      main.innerHTML =
        '<section class="hero-head">' +
          '<h1>Viral Shorts Production Roadmap</h1>' +
          '<div class="meta-row">' +
            '<span class="tabular">' + esc(shipped) + ' shipped in 4K</span>' +
            '<span>·</span>' +
            '<span class="tabular">' + esc(active) + ' in progress</span>' +
            '<span>·</span>' +
            '<span class="tabular">' + esc(state.roadmap.length - shipped - active) + ' queued</span>' +
          '</div>' +
        '</section>' +
        '<section>' +
          '<div class="section-head">' +
            '<div class="tabs">' +
              '<button class="tab-btn ' + (state.roadmapFilter === "all" ? "active" : "") + '" type="button" data-rf="all">All (' + state.roadmap.length + ')</button>' +
              '<button class="tab-btn ' + (state.roadmapFilter === "Shipped 4K" ? "active" : "") + '" type="button" data-rf="Shipped 4K">Shipped 4K (' + shipped + ')</button>' +
              '<button class="tab-btn ' + (state.roadmapFilter === "In Progress" ? "active" : "") + '" type="button" data-rf="In Progress">In Progress (' + active + ')</button>' +
              '<button class="tab-btn ' + (state.roadmapFilter === "Planned" ? "active" : "") + '" type="button" data-rf="Planned">Planned</button>' +
            '</div>' +
            '<input id="rm-search" class="search-input" type="search" placeholder="Filter topics or folder..." value="' + esc(state.roadmapQuery) + '" />' +
          '</div>' +
          '<div class="panel"><div class="table-wrap"><table><thead><tr>' +
            '<th class="num">#</th><th>Folder</th><th>Episode Title</th><th>Status</th>' +
          '</tr></thead><tbody>' +
          (filtered.length ? filtered.map((r) => {
            const cls = r.state === "Shipped 4K" ? "status-ok" : (r.state === "In Progress" ? "status-warn" : "");
            return '<tr>' +
              '<td class="num mono">' + esc(r.index) + '</td>' +
              '<td class="mono">' + esc(r.slug) + '</td>' +
              '<td>' + esc(r.title) + '</td>' +
              '<td class="' + cls + '">' + esc(r.statusText || r.state) + '</td>' +
            '</tr>';
          }).join("") : '<tr><td colspan="4">No matching topics found.</td></tr>') +
          '</tbody></table></div></div>' +
        '</section>';

      main.querySelectorAll("button[data-rf]").forEach((b) => {
        b.addEventListener("click", () => {
          state.roadmapFilter = b.dataset.rf;
          render();
        });
      });
      const inp = document.getElementById("rm-search");
      inp?.addEventListener("input", (e) => {
        state.roadmapQuery = e.target.value;
        render();
        const nextInp = document.getElementById("rm-search");
        if (nextInp) {
          nextInp.focus();
          nextInp.setSelectionRange(nextInp.value.length, nextInp.value.length);
        }
      });
    }

    function openDrawer() {
      document.body.classList.add("drawer-open");
    }
    function closeDrawer() {
      document.body.classList.remove("drawer-open");
    }

    function render() {
      renderSidebar();
      if (state.view === "roadmap") renderRoadmapView();
      else renderEpisodeView();
    }

    document.getElementById("btn-menu").addEventListener("click", openDrawer);
    document.getElementById("btn-close-drawer").addEventListener("click", closeDrawer);
    document.getElementById("drawer-backdrop").addEventListener("click", closeDrawer);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeDrawer();
    });
    document.getElementById("nav-roadmap").addEventListener("click", () => {
      state.view = "roadmap";
      closeDrawer();
      render();
    });
    document.getElementById("btn-run-qa").addEventListener("click", runQaForCurrent);
    document.getElementById("btn-render-720").addEventListener("click", () => triggerCloudRender("720p"));
    document.getElementById("btn-render-4k").addEventListener("click", () => triggerCloudRender("4k"));

    loadStudio();
  </script>
</body>
</html>`;

export async function handleRequest(req, res) {
  try {
    const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
    if (url.pathname === "/api/episodes" && req.method === "GET") {
      return sendJson(res, 200, { episodes: listEpisodes() });
    }
    if (url.pathname === "/api/roadmap" && req.method === "GET") {
      return sendJson(res, 200, { roadmap: parseRoadmap() });
    }
    if (url.pathname === "/api/render/config" && req.method === "GET") {
      const envCfg = getRenderEnv();
      return sendJson(res, 200, {
        configured: envCfg.configured,
        repo: envCfg.repo,
        ref: envCfg.ref,
        workflowFile: WORKFLOW_FILE,
      });
    }
    if (url.pathname === "/api/render/dispatch" && req.method === "POST") {
      const body = await readJsonBody(req);
      const checked = validateModalEpisode(body.episode, EPISODES_DIR);
      if (!checked.ok) {
        return sendJson(res, 400, { ok: false, error: checked.error });
      }
      const envCfg = getRenderEnv();
      const links = buildReleaseLinks(envCfg.repo, checked.slug);
      let dispatch;
      try {
        dispatch = buildWorkflowDispatchPayload({
          episode: checked.slug,
          preset: body.preset,
          workers: body.workers ?? 10,
          samples: body.samples ?? 16,
          ref: envCfg.ref,
        });
      } catch (e) {
        return sendJson(res, 400, { ok: false, error: String(e.message || e), links });
      }

      if (!envCfg.configured) {
        return sendJson(res, 200, {
          ok: false,
          needsConfig: true,
          error: "Server GITHUB_TOKEN is not configured yet. Add GITHUB_TOKEN (Actions: Read & Write) in AI Studio Secrets to launch Modal renders in 1 click.",
          links,
        });
      }

      const preflight = await githubFetch(
        `/repos/${envCfg.repo}/contents/episodes/${checked.slug}/render_on_modal.py?ref=${encodeURIComponent(dispatch.ref)}`,
        { method: "GET", token: envCfg.token }
      );
      if (preflight.status === 404) {
        return sendJson(res, 200, {
          ok: false,
          needsConfig: true,
          error: `Episode '${checked.slug}' is not pushed to GitHub (${envCfg.repo}@${dispatch.ref}) yet. Save/Push to GitHub first, then tap Render again!`,
          links,
        });
      }

      const ghRes = await githubFetch(
        `/repos/${envCfg.repo}/actions/workflows/${WORKFLOW_FILE}/dispatches`,
        {
          method: "POST",
          token: envCfg.token,
          body: { ref: dispatch.ref, inputs: dispatch.inputs },
        }
      );
      if (!ghRes.ok) {
        let ghMsg = `GitHub API returned HTTP ${ghRes.status}`;
        try {
          const errJson = await ghRes.json();
          if (errJson?.message) ghMsg = `${ghMsg}: ${errJson.message}`;
        } catch {
          // Ignore non-JSON error body
        }
        return sendJson(res, ghRes.status >= 400 && ghRes.status < 500 ? ghRes.status : 502, {
          ok: false,
          error: ghMsg,
          links,
        });
      }

      return sendJson(res, 202, {
        ok: true,
        episode: checked.slug,
        preset: dispatch.meta.preset,
        message: `Queued ${dispatch.meta.label} on Modal (${dispatch.meta.workers} GPUs) for '${checked.slug}'.`,
        links,
      });
    }
    if (url.pathname === "/api/render/status" && req.method === "GET") {
      const checked = validateModalEpisode(url.searchParams.get("episode"), EPISODES_DIR);
      if (!checked.ok) {
        return sendJson(res, 400, { ok: false, error: checked.error, runs: [] });
      }
      const envCfg = getRenderEnv();
      const links = buildReleaseLinks(envCfg.repo, checked.slug);
      try {
        const ghRes = await githubFetch(
          `/repos/${envCfg.repo}/actions/workflows/${WORKFLOW_FILE}/runs?per_page=5`,
          { method: "GET", token: envCfg.configured ? envCfg.token : "" }
        );
        if (!ghRes.ok) {
          return sendJson(res, 200, {
            ok: false,
            configured: envCfg.configured,
            runs: [],
            links,
          });
        }
        const payload = await ghRes.json();
        const runs = Array.isArray(payload.workflow_runs)
          ? payload.workflow_runs.map(summarizeWorkflowRun).filter(Boolean)
          : [];
        return sendJson(res, 200, {
          ok: true,
          configured: envCfg.configured,
          runs,
          links,
        });
      } catch {
        return sendJson(res, 200, {
          ok: false,
          configured: envCfg.configured,
          runs: [],
          links,
        });
      }
    }
    if (url.pathname === "/api/qa" && req.method === "GET") {
      const checked = resolveSafeEpisodeDir(url.searchParams.get("episode"), EPISODES_DIR);
      if (!checked.ok) {
        return sendJson(res, 404, { error: checked.error });
      }
      const framingPath = path.resolve(checked.dir, "src", "verify_framing.py");
      const labelsPath = path.resolve(checked.dir, "src", "labels_3d.py");
      const framing = framingPath.startsWith(checked.dir + path.sep) && fs.existsSync(framingPath)
        ? await runPythonScript(framingPath)
        : null;
      const labels = labelsPath.startsWith(checked.dir + path.sep) && fs.existsSync(labelsPath)
        ? await runPythonScript(labelsPath)
        : null;
      return sendJson(res, 200, { episode: checked.slug, framing, labels });
    }
    if (url.pathname === "/health") {
      return sendJson(res, 200, { ok: true, port: PORT });
    }
    if (url.pathname === "/favicon.ico") {
      res.writeHead(204);
      res.end();
      return;
    }
    if (url.pathname === "/" || url.pathname === "/index.html") {
      res.writeHead(200, {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store",
      });
      res.end(INDEX_HTML);
      return;
    }
    res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Not found");
  } catch (err) {
    sendJson(res, 500, { error: String(err?.message || err) });
  }
}

const isDirectEntry =
  process.env.VERCEL !== "1" &&
  process.argv[1] &&
  path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (isDirectEntry) {
  const server = http.createServer(handleRequest);

  server.on("error", (err) => {
    console.error("Dev server error:", err);
    process.exit(1);
  });

  for (const sig of ["SIGINT", "SIGTERM"]) {
    process.on(sig, () => {
      server.close(() => process.exit(0));
    });
  }

  server.listen(PORT, "0.0.0.0", () => {
    console.log(`Science Shorts Studio dev server running at http://localhost:${PORT} (0.0.0.0:${PORT})`);
  });
}

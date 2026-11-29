import fs from "node:fs";
import path from "node:path";

export const DEFAULT_GITHUB_REPO = "ssghtc002-sudo/isaac-newton-gravity-prism-3d";
export const DEFAULT_GITHUB_REF = "main";
export const WORKFLOW_FILE = "render-episode-4k.yml";

const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const REPO_RE = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;
const REF_RE = /^[A-Za-z0-9._/-]{1,80}$/;

export function clampInt(value, fallback, min, max) {
  const n = Number.parseInt(String(value ?? ""), 10);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, n));
}

export function resolveSafeEpisodeDir(rawSlug, episodesDir) {
  const slug = String(rawSlug ?? "").trim();
  if (!SLUG_RE.test(slug)) {
    return { ok: false, error: "Invalid episode slug format." };
  }
  const baseDir = path.resolve(episodesDir);
  const resolved = path.resolve(baseDir, slug);
  if (!resolved.startsWith(baseDir + path.sep)) {
    return { ok: false, error: "Episode path escaped episodes directory." };
  }
  if (!fs.existsSync(resolved) || !fs.statSync(resolved).isDirectory()) {
    return { ok: false, error: `Episode '${slug}' not found.` };
  }
  return { ok: true, slug, dir: resolved };
}

export function validateModalEpisode(rawSlug, episodesDir) {
  const res = resolveSafeEpisodeDir(rawSlug, episodesDir);
  if (!res.ok) return res;
  const modalScript = path.resolve(res.dir, "render_on_modal.py");
  if (!modalScript.startsWith(res.dir + path.sep) || !fs.existsSync(modalScript)) {
    return { ok: false, error: `Episode '${res.slug}' does not have render_on_modal.py.` };
  }
  return { ok: true, slug: res.slug, dir: res.dir, modalScript };
}

export function validateGithubRepo(rawRepo) {
  const repo = String(rawRepo || DEFAULT_GITHUB_REPO).trim();
  if (!REPO_RE.test(repo) || repo.includes("..")) {
    throw new Error("Invalid GITHUB_REPO configuration (expected owner/repo).");
  }
  return repo;
}

export function validateGithubRef(rawRef) {
  const ref = String(rawRef || DEFAULT_GITHUB_REF).trim();
  if (!REF_RE.test(ref) || ref.includes("..") || ref.startsWith("/") || ref.endsWith("/")) {
    throw new Error("Invalid GITHUB_REF configuration.");
  }
  return ref;
}

export function safeGithubUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== "string") return "";
  try {
    const u = new URL(rawUrl);
    if (u.protocol !== "https:") return "";
    if (u.hostname !== "github.com" && u.hostname !== "objects.githubusercontent.com") {
      return "";
    }
    return u.toString();
  } catch {
    return "";
  }
}

export function buildWorkflowDispatchPayload({
  episode,
  preset,
  workers = 10,
  samples = 16,
  ref = DEFAULT_GITHUB_REF,
}) {
  if (!SLUG_RE.test(String(episode || ""))) {
    throw new Error("Invalid episode slug.");
  }
  const normalizedPreset = String(preset || "").trim().toLowerCase();
  if (normalizedPreset !== "720p" && normalizedPreset !== "4k") {
    throw new Error("Preset must be '720p' or '4k'.");
  }

  const cleanRef = validateGithubRef(ref);
  const cleanWorkers = clampInt(workers, 10, 1, 10);
  const isDraft = normalizedPreset === "720p";
  const cleanSamples = isDraft ? 8 : clampInt(samples, 16, 8, 32);

  return {
    ref: cleanRef,
    inputs: {
      episode: String(episode),
      workers: String(cleanWorkers),
      samples: String(cleanSamples),
      upscale_4k: isDraft ? "false" : "true",
      draft_preview: isDraft ? "true" : "false",
    },
    meta: {
      preset: normalizedPreset,
      label: isDraft ? "720p Draft (30 fps · 8 spp)" : "True 4K 60fps (2160×3840 · 16 spp)",
      workers: cleanWorkers,
      samples: cleanSamples,
    },
  };
}

export function buildReleaseLinks(repo, slug) {
  const cleanRepo = validateGithubRepo(repo);
  if (!SLUG_RE.test(String(slug || ""))) {
    throw new Error("Invalid episode slug.");
  }
  const safeName = slug.replace(/-/g, "_");
  return {
    actionsUrl: safeGithubUrl(`https://github.com/${cleanRepo}/actions/workflows/${WORKFLOW_FILE}`),
    draftReleaseUrl: safeGithubUrl(`https://github.com/${cleanRepo}/releases/download/${slug}-draft/${safeName}_draft_720p.mp4`),
    fourKReleaseUrl: safeGithubUrl(`https://github.com/${cleanRepo}/releases/download/${slug}-4k/${safeName}_4k.mp4`),
    draftTag: `${slug}-draft`,
    fourKTag: `${slug}-4k`,
  };
}

export function summarizeWorkflowRun(run) {
  if (!run || typeof run !== "object") return null;
  return {
    id: Number(run.id) || 0,
    runNumber: Number(run.run_number) || 0,
    status: String(run.status || "unknown"),
    conclusion: run.conclusion ? String(run.conclusion) : null,
    displayTitle: String(run.display_title || run.name || "Modal Cloud Render"),
    createdAt: String(run.created_at || ""),
    updatedAt: String(run.updated_at || ""),
    htmlUrl: safeGithubUrl(run.html_url),
  };
}

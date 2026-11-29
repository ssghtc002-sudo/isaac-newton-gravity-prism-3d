import test from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  buildWorkflowDispatchPayload,
  buildReleaseLinks,
  resolveSafeEpisodeDir,
  safeGithubUrl,
  summarizeWorkflowRun,
  validateGithubRepo,
  validateModalEpisode,
} from "./modalRenderApi.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const EPISODES_DIR = path.resolve(__dirname, "..", "episodes");

test("buildWorkflowDispatchPayload builds exact 720p draft inputs", () => {
  const payload = buildWorkflowDispatchPayload({
    episode: "knuckle-crack",
    preset: "720p",
    workers: 10,
  });
  assert.equal(payload.ref, "main");
  assert.deepEqual(payload.inputs, {
    episode: "knuckle-crack",
    workers: "10",
    samples: "8",
    upscale_4k: "false",
    draft_preview: "true",
  });
});

test("buildWorkflowDispatchPayload builds exact 4K 60fps inputs and clamps bounds", () => {
  const payload = buildWorkflowDispatchPayload({
    episode: "knuckle-crack",
    preset: "4k",
    workers: 99,
    samples: 16,
  });
  assert.deepEqual(payload.inputs, {
    episode: "knuckle-crack",
    workers: "10",
    samples: "16",
    upscale_4k: "true",
    draft_preview: "false",
  });
});

test("buildWorkflowDispatchPayload rejects invalid preset and unsafe slug", () => {
  assert.throws(() => buildWorkflowDispatchPayload({ episode: "knuckle-crack", preset: "8k" }));
  assert.throws(() => buildWorkflowDispatchPayload({ episode: "../etc/passwd", preset: "4k" }));
});

test("validateModalEpisode confines paths and finds knuckle-crack", () => {
  const ok = validateModalEpisode("knuckle-crack", EPISODES_DIR);
  assert.equal(ok.ok, true);
  assert.equal(ok.slug, "knuckle-crack");

  const traversal = resolveSafeEpisodeDir("../server.mjs", EPISODES_DIR);
  assert.equal(traversal.ok, false);
});

test("safeGithubUrl allows only https github.com URLs", () => {
  assert.equal(
    safeGithubUrl("https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d/actions/runs/123"),
    "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d/actions/runs/123"
  );
  assert.equal(safeGithubUrl("javascript:alert(1)"), "");
  assert.equal(safeGithubUrl("http://127.0.0.1:3000/evil"), "");
  assert.equal(safeGithubUrl("https://evil.example/run"), "");
});

test("buildReleaseLinks formats direct 720p and 4K release URLs", () => {
  const links = buildReleaseLinks("ssghtc002-sudo/isaac-newton-gravity-prism-3d", "knuckle-crack");
  assert.match(links.draftReleaseUrl, /knuckle-crack-draft\/knuckle_crack_draft_720p\.mp4$/);
  assert.match(links.fourKReleaseUrl, /knuckle-crack-4k\/knuckle_crack_4k\.mp4$/);
});

test("validateGithubRepo rejects malformed repos", () => {
  assert.equal(validateGithubRepo("owner/repo"), "owner/repo");
  assert.throws(() => validateGithubRepo("owner/../other"));
  assert.throws(() => validateGithubRepo("https://evil.com/a/b"));
});

test("summarizeWorkflowRun sanitizes untrusted html_url", () => {
  const summary = summarizeWorkflowRun({
    id: 42,
    run_number: 7,
    status: "in_progress",
    conclusion: null,
    display_title: "Render Studio Episode 4K",
    html_url: "javascript:alert(1)",
  });
  assert.equal(summary.id, 42);
  assert.equal(summary.htmlUrl, "");
});

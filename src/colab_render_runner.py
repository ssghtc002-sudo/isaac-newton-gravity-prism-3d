"""
colab_render_runner.py — 1-Click Google Colab / single-GPU Cycles renderer for any `episodes/<ep>` (`<= 350` lines).

Zero-`bpy` orchestrator used by `colab/render_studio_episode_4k_colab.ipynb` (also works on any Linux GPU box):
  * GPU auto-detect: RT-core GPUs (RTX PRO 6000 / L4 / L40S / T4 / A10 / RTX) -> `OPTIX` + GPU OIDN;
    non-RT (A100 / H100 / V100 / P100 / B200) -> `CUDA` first (skips the multi-minute OptiX PTX JIT stall).
  * N concurrent Blender workers on ONE GPU (3 on 80+ GB G4, 2 on 22+ GB, 1 on T4) with interleaved frames.
  * Resume-safe: complete PNGs (`IEND` gate) are skipped; every finished contiguous chunk is encoded to a
    near-lossless MP4 checkpoint in `--persist-dir` (Google Drive) and its PNGs deleted -> disconnects lose ~1 chunk.
  * Modes: `4k` (2160x3840 @ 60), `4k_up` (1080p render -> Lanczos 4K), `1080p`, `draft`, `qa` (custom `--qa-frames` or `strip` -> contact sheets).

Usage:
  python3 src/colab_render_runner.py --episode tattoo-macrophage-war --mode 4k \
      --blender /content/blender/blender --persist-dir /content/drive/MyDrive/Studio4K_Renders/_checkpoints
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import colab_encode_publish as enc  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
NON_RT_GPUS = ("A100", "H100", "H200", "V100", "P100", "B200", "GH200", "K80")


def detect_gpu() -> dict:
    """Return `{name, vram_gb, rt_cores, backend}` from `nvidia-smi` (CPU fallback when no GPU)."""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], text=True,
        ).strip().splitlines()[0]
        name, mem = [x.strip() for x in out.split(",")[:2]]
        vram = float(mem) / 1024.0
    except (OSError, subprocess.CalledProcessError, IndexError, ValueError):
        return {"name": "CPU (no NVIDIA GPU)", "vram_gb": 0.0, "rt_cores": False, "backend": "CPU"}
    rt = not any(tag in name.upper() for tag in NON_RT_GPUS)
    return {"name": name, "vram_gb": round(vram, 1), "rt_cores": rt, "backend": "OPTIX" if rt else "CUDA"}


def host_resources() -> tuple[int, float]:
    cpus = os.cpu_count() or 2
    try:
        kb = next(int(ln.split()[1]) for ln in open("/proc/meminfo") if ln.startswith("MemTotal"))
        return cpus, kb / 1024.0 / 1024.0
    except (OSError, StopIteration, ValueError):
        return cpus, 12.0


def auto_workers(gpu: dict, cpus: int, ram_gb: float) -> int:
    """Concurrent Blender processes that keep one GPU saturated without VRAM/RAM/CPU oversubscription."""
    v = gpu["vram_gb"]
    by_vram = 3 if v >= 80 else (2 if v >= 22 else 1)
    return max(1, min(by_vram, int(ram_gb // 10), max(1, cpus // 2)))


def find_build_script(ep_dir: Path) -> Path:
    hits = sorted((ep_dir / "src").glob("build_*_scene.py"))
    if not hits:
        raise FileNotFoundError(f"No src/build_*_scene.py in {ep_dir}")
    return hits[0]


def detect_episode_timing(ep_dir: Path) -> tuple[int, int]:
    """Auto-read `(TOTAL_FRAMES, FPS)` from `episodes/<ep>/src/*_contract.py` (fallback `(1800, 60)`)."""
    import re
    for path in sorted((ep_dir / "src").glob("*_contract.py")):
        txt = path.read_text(encoding="utf-8", errors="ignore")
        m_f = re.search(r"^\s*TOTAL_FRAMES\s*(?::[^=]+)?=\s*(\d+)", txt, re.M)
        m_fps = re.search(r"^\s*FPS\s*(?::[^=]+)?=\s*(\d+)", txt, re.M)
        if m_f:
            return int(m_f.group(1)), (int(m_fps.group(1)) if m_fps else 60)
    return 1800, 60


def worker_env(gpu: dict, cache_dir: Path, threads: int) -> dict[str, str]:
    env = os.environ.copy()
    root = Path(os.environ.get("STUDIO_GPU_CACHE", "/content/.gpu_cache"))
    for sub in ("optix", "nv", "tmp"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    env.update(
        STUDIO_CC0_CACHE=str(cache_dir), BLENDER_FAST_TMP_PNG="1", OMP_NUM_THREADS=str(threads),
        CYCLES_BACKEND=gpu["backend"] if gpu["backend"] != "CPU" else "CUDA",
        OIDN_GPU="1" if gpu["rt_cores"] else "0", OPTIX_CACHE_PATH=str(root / "optix"),
        CUDA_CACHE_PATH=str(root / "nv"), TMPDIR=str(root / "tmp"),
    )
    if gpu["backend"] == "CUDA":
        env["STUDIO_FORCE_BACKEND"] = "CUDA"
    return env


def blender_cmd(a: argparse.Namespace, build: Path, frames: list[int], out_dir: Path, scale: int, samples: int,
                threads: int) -> list[str]:
    extra = ["--render-fps", str(a.fps)] if getattr(a, "source_fps", a.fps) != a.fps else []
    return [
        a.blender, "-b", "--enable-autoexec", "--python-exit-code", "1", "-t", str(threads),
        "--python", str(build.relative_to(build.parents[1])), "--",
        "--preview-frames", ",".join(str(f) for f in frames), "--samples", str(samples),
        "--scale", str(scale), "--frames-dir", str(out_dir), "--use-8bit", *extra,
    ]


def warmup(a, ep_dir: Path, build: Path, env: dict, cache_dir: Path) -> None:
    """1 tiny frame: downloads CC0 assets once (no worker races) + compiles/caches OptiX kernels."""
    marker = cache_dir / f".warm_{a.episode}"
    if marker.exists() and not a.force_warmup:
        print(f"[Warmup] cache already warm for {a.episode} (delete {marker} to redo)", flush=True)
        return
    tmp = Path("/tmp/colab_warmup")
    shutil.rmtree(tmp, ignore_errors=True)
    t0 = time.time()
    print("[Warmup] building scene once at 10% / 1 spp to prefetch assets + compile kernels...", flush=True)
    res = subprocess.run(blender_cmd(a, build, [1], tmp, 10, 1, os.cpu_count() or 2), cwd=ep_dir, env=env,
                         capture_output=True, text=True)
    if res.returncode != 0:
        print("\n".join((res.stdout + res.stderr).splitlines()[-40:]))
        raise RuntimeError("Warm-up scene build failed (see log tail above)")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(time.strftime("%F %T"))
    print(f"[Warmup] done in {time.time() - t0:.0f}s", flush=True)


def run_workers(a, ep_dir, build, frames, out_dir, scale, samples, n_workers, env, threads, on_tick=None) -> int:
    """Spawn N staggered Blender workers on interleaved frame stripes; return #failed workers."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stripes = [s for s in (frames[i::n_workers] for i in range(n_workers)) if s]
    logs_dir = Path(a.work_dir) / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    procs = []
    for i, stripe in enumerate(stripes):
        log = open(logs_dir / f"worker_{i}.log", "w")
        procs.append((subprocess.Popen(blender_cmd(a, build, stripe, out_dir, scale, samples, threads), cwd=ep_dir,
                                       env=env, stdout=log, stderr=subprocess.STDOUT), log, i))
        print(f"[Worker {i}] started: {len(stripe)} frames ({stripe[0]}..{stripe[-1]} step {n_workers})", flush=True)
        if i < len(stripes) - 1:
            time.sleep(a.stagger)
    while any(p.poll() is None for p, _, _ in procs):
        if on_tick:
            on_tick(False)
        time.sleep(10)
    failed = 0
    for p, log, i in procs:
        log.close()
        if p.returncode != 0:
            failed += 1
            tail = (logs_dir / f"worker_{i}.log").read_text(errors="ignore").splitlines()[-30:]
            print(f"[Worker {i}] FAILED (code {p.returncode}) — log tail:\n" + "\n".join(tail), flush=True)
    if on_tick:
        on_tick(True)
    return failed


class ChunkCheckpointer:
    """Encodes finished contiguous chunks to `<persist>/chunk_XXX.mp4` (one ffmpeg at a time) + live ETA."""

    def __init__(self, frames_dir: Path, ckpt_dir: Path, ranges, fps: int, keep_frames: bool, total: int):
        self.fdir, self.ckpt, self.ranges, self.fps, self.keep = frames_dir, ckpt_dir, ranges, fps, keep_frames
        self.total, self.t0, self.last_print, self.proc, self.cur = total, time.time(), 0.0, None, None
        self.start_done = self.done_frames()

    def chunk_path(self, k: int) -> Path:
        return self.ckpt / f"chunk_{k:03d}.mp4"

    def chunk_done(self, k: int) -> bool:
        p = self.chunk_path(k)
        return p.is_file() and p.stat().st_size > 1000

    def done_frames(self) -> int:
        n = 0
        for k, (f0, f1) in enumerate(self.ranges):
            n += (f1 - f0 + 1) if self.chunk_done(k) else sum(
                enc.png_ok(self.fdir / f"frame_{f:04d}.png") for f in range(f0, f1 + 1))
        return n

    def todo_frames(self) -> list[int]:
        return [f for k, (f0, f1) in enumerate(self.ranges) if not self.chunk_done(k)
                for f in range(f0, f1 + 1) if not enc.png_ok(self.fdir / f"frame_{f:04d}.png")]

    def _finish_encode(self) -> None:
        k, tmp = self.cur
        if self.proc.returncode == 0:
            part = self.ckpt / f".chunk_{k:03d}.part.mp4"
            shutil.copyfile(tmp, part)  # local encode -> Drive copy (Drive FUSE dislikes mp4 seek-writes)
            part.replace(self.chunk_path(k))
            tmp.unlink(missing_ok=True)
            print(f"\n[Checkpoint] chunk {k:03d} saved -> {self.chunk_path(k)}", flush=True)
            if not self.keep:
                f0, f1 = self.ranges[k]
                for f in range(f0, f1 + 1):
                    (self.fdir / f"frame_{f:04d}.png").unlink(missing_ok=True)
        else:
            tmp.unlink(missing_ok=True)
            print(f"\n[Checkpoint WARN] chunk {k:03d} encode failed (will retry)", flush=True)
        self.proc, self.cur = None, None

    def tick(self, final: bool) -> None:
        if self.proc is not None and (self.proc.poll() is not None or final):
            self.proc.wait()
            self._finish_encode()
        for k, (f0, f1) in enumerate(self.ranges):
            if self.proc is not None:
                break
            if self.chunk_done(k) or not all(enc.png_ok(self.fdir / f"frame_{f:04d}.png") for f in range(f0, f1 + 1)):
                continue
            tmp = self.fdir.parent / f"_enc_chunk_{k:03d}.mp4"
            self.proc = subprocess.Popen(enc.encode_chunk_cmd(self.fdir, f0, f1, self.fps, tmp))
            self.cur = (k, tmp)
            if final:
                self.proc.wait()
                self._finish_encode()
        if time.time() - self.last_print >= 30 or final:
            self.last_print = time.time()
            done = self.done_frames()
            el = time.time() - self.t0
            rate = max(0, done - self.start_done) / max(1.0, el)
            eta = (self.total - done) / rate / 60 if rate > 0 else float("nan")
            print(f"[Render] {done}/{self.total} ({100 * done / self.total:.1f}%) | {rate * 60:.1f} f/min | "
                  f"elapsed {el / 60:.1f} min | ETA {eta:.1f} min", flush=True)


def render_video(a, ep_dir: Path, build: Path, gpu: dict, env: dict, n_workers: int, threads: int) -> Path:
    scale, _, _, _, _, tag = enc.MODES[a.mode]
    fps_tag = f"_{a.fps}fps" if getattr(a, "source_fps", a.fps) != a.fps else ""
    run = f"{a.episode}_{a.mode}{fps_tag}_{a.samples}spp"
    frames_dir = Path(a.work_dir) / "frames" / run
    ckpt = Path(a.persist_dir or Path(a.work_dir) / "checkpoints") / run
    frames_dir.mkdir(parents=True, exist_ok=True)
    ckpt.mkdir(parents=True, exist_ok=True)
    meta = ckpt / "run_meta.json"
    if meta.is_file():
        a.chunk_size = int(json.loads(meta.read_text()).get("chunk_size", a.chunk_size))
    meta.write_text(json.dumps({"episode": a.episode, "mode": a.mode, "samples": a.samples, "scale": scale,
                                "chunk_size": a.chunk_size, "total_frames": a.total_frames, "fps": a.fps}))
    cp = ChunkCheckpointer(frames_dir, ckpt, enc.chunk_ranges(a.total_frames, a.chunk_size), a.fps,
                           a.keep_frames, a.total_frames)
    for attempt in range(1, a.retries + 2):
        cp.tick(True)
        todo = cp.todo_frames()
        if not todo:
            break
        print(f"[Round {attempt}] {len(todo)} frames left -> {n_workers} worker(s) @ {scale}% / {a.samples} spp on "
              f"{gpu['name']} ({env['CYCLES_BACKEND']}, OIDN_GPU={env['OIDN_GPU']})", flush=True)
        run_workers(a, ep_dir, build, todo, frames_dir, scale, a.samples, n_workers, env, threads, cp.tick)
    cp.tick(True)
    missing = [k for k in range(len(cp.ranges)) if not cp.chunk_done(k)]
    if missing:
        raise RuntimeError(f"Chunks still missing after retries: {missing} — just re-run this cell to resume.")

    enc.check_or_rebuild_audio(ep_dir)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    final = out_dir / f"{a.episode.replace('-', '_')}_{tag}{fps_tag}.mp4"
    lst = enc.write_concat_list([cp.chunk_path(k) for k in range(len(cp.ranges))], frames_dir.parent / "concat.txt")
    t0 = time.time()
    print(f"[Encode] studio finish -> {final.name} ({'h264_nvenc' if a.nvenc else 'libx264 CRF 15'})...", flush=True)
    subprocess.run(enc.final_mux_cmd(lst, ep_dir, a.mode, a.fps, final, a.nvenc), cwd=ep_dir, check=True)
    rep = enc.ffprobe_report(final)
    probs = enc.verify_delivery(rep, a.mode, a.fps, a.total_frames)
    print(f"[Encode] {final.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.0f}s | ffprobe {rep} | "
          f"{'PASSED' if not probs else 'WARN: ' + '; '.join(probs)}", flush=True)
    return final


def render_qa(a, ep_dir: Path, build: Path, env: dict, n_workers: int, threads: int) -> Path:
    if a.qa_frames.strip().lower() in ("", "strip"):
        frames = list(range(1, a.total_frames + 1, 30))
        scale = a.qa_scale or 67
    else:
        frames = [int(x) for x in a.qa_frames.split(",") if x.strip()]
        scale = a.qa_scale or 100
    qa_dir = Path(a.work_dir) / "qa_frames" / a.episode
    shutil.rmtree(qa_dir, ignore_errors=True)  # QA must always reflect the latest repo code
    run_workers(a, ep_dir, build, frames, qa_dir, scale, a.samples, min(n_workers, len(frames)), env, threads)
    import qa_strip  # noqa: E402  (repo src/, zero-bpy)

    tel, sheets = qa_strip.run_qa_strip_audit(qa_dir, qa_dir, fps=a.fps, mode="general")
    print(f"[QA] {tel['frame_count']} frames @ {scale}% | passed={tel['passed']} warnings={tel['warning_count']}")
    for w in tel["warnings"]:
        print(f"  [WARN] {w}")
    for s in sheets:
        print(f"  [SHEET] {s}")
    return qa_dir


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Colab / single-GPU resume-safe episode renderer")
    ap.add_argument("--episode", default="how-nuke-works")
    ap.add_argument("--mode", choices=("4k", "4k_up", "1080p", "720p", "draft", "qa"), default="720p")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--workers", type=int, default=0, help="0 = auto from GPU VRAM / RAM / CPUs")
    ap.add_argument("--blender", default="/content/blender/blender")
    ap.add_argument("--work-dir", default="/content/studio_work")
    ap.add_argument("--persist-dir", default="", help="chunk checkpoints (put on Google Drive for resume)")
    ap.add_argument("--cache-dir", default="/content/studio_cache/cc0")
    ap.add_argument("--out-dir", default="/content/studio_out")
    ap.add_argument("--total-frames", type=int, default=0, help="0 = auto-detect from *_contract.py")
    ap.add_argument("--fps", type=int, default=0, help="0 = auto-detect from *_contract.py")
    ap.add_argument("--chunk-size", type=int, default=150)
    ap.add_argument("--qa-frames", default="strip", help="'strip' (every 0.5 s) or CSV like 1,48,135,480")
    ap.add_argument("--qa-scale", type=int, default=0)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--stagger", type=float, default=8.0)
    ap.add_argument("--keep-frames", action="store_true")
    ap.add_argument("--nvenc", action="store_true", help="fast GPU final encode instead of libx264")
    ap.add_argument("--force-warmup", action="store_true")
    ap.add_argument("--skip-warmup", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print plan + commands only")
    a = ap.parse_args(argv)

    ep_dir = REPO_ROOT / "episodes" / a.episode
    build = find_build_script(ep_dir)
    auto_f, auto_fps = detect_episode_timing(ep_dir)
    a.source_fps = auto_fps
    a.fps = a.fps or auto_fps
    a.total_frames = a.total_frames or (round(auto_f * a.fps / auto_fps) if a.fps != auto_fps else auto_f)
    gpu, (cpus, ram) = detect_gpu(), host_resources()
    n_workers = a.workers or auto_workers(gpu, cpus, ram)
    threads = max(2, cpus // n_workers)
    cache_dir = Path(a.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    env = worker_env(gpu, cache_dir, threads)
    print(f"[Plan] {a.episode} ({a.total_frames}f @ {a.fps}fps) | mode={a.mode} | {gpu['name']} {gpu['vram_gb']} GB "
          f"(RT={gpu['rt_cores']}, {env['CYCLES_BACKEND']}) | {cpus} vCPU / {ram:.0f} GB RAM -> {n_workers} worker(s) "
          f"x {threads} threads | build={build.name}", flush=True)
    if a.dry_run:
        scale = enc.MODES[a.mode][0] if a.mode in enc.MODES else 100
        print("[Dry-run] worker cmd:", " ".join(blender_cmd(a, build, [1, 2, 3], Path("/tmp/x"), scale, a.samples,
                                                              threads)))
        return 0
    if not Path(a.blender).is_file():
        raise FileNotFoundError(f"Blender not found at {a.blender} (run the setup cell first)")
    if not a.skip_warmup:
        warmup(a, ep_dir, build, env, cache_dir)
    if a.mode == "qa":
        render_qa(a, ep_dir, build, env, n_workers, threads)
    else:
        print(f"[DONE] {render_video(a, ep_dir, build, gpu, env, n_workers, threads)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

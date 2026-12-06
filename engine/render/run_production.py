#!/usr/bin/env python3
"""run_production.py -- top-level resumable production-run orchestrator (Task #35).

Drives the full silent-render + assemble + audio-mix pipeline for one scene_plan.json,
end to end, as a single command that can be safely re-run after any interruption
(crash, OOM, a timeout, a user Ctrl-C) WITHOUT re-rendering work that is already done.

Before this script existed, a full production run (e.g. Task #19/#20) had to be driven
by hand: build each scene's HTML, call capture.mjs on it, then assemble.mjs, then
audio/mix.py -- a manual loop with no single resumable entry point. capture.mjs already
checkpoints a single scene's render internally (Task #35's own chunk-level work, see its
module docstring), but nothing above it tracked which of potentially dozens of scenes in
a long-form plan were already finished, so recovering from an interruption meant a human
had to reconstruct that state by inspecting the work directory by hand.

Resume model, deliberately "disk is the source of truth, not a side ledger": this script
writes a checkpoint.json into --work-dir purely as a human-readable progress report (scene
timings, last error). It is NEVER consulted to decide whether to skip work -- that decision
is always made by re-checking the real artifacts on disk (capture.mjs's own content-hash
".done" markers for each scene's render; output-newer-than-inputs mtime checks for the
assemble and mix steps). Deleting checkpoint.json therefore cannot cause either a silent
skip of unfinished work or a wasteful re-render of already-finished work -- the next run
just re-derives the same resume state straight from disk, exactly as this run would.

Usage:
  python3 run_production.py --scene-plan PROJECT/scene_plan.json --work-dir PROJECT/render_work \\
      --out PROJECT/final.mp4 [--fps 30] [--size 1920x1080] [--encoder libx264] \\
      [--chunk-seconds 10] [--narration NARR.wav] [--music MUSIC.wav] [--sfx events.json] \\
      [--target-lufs -14] [--target-tp -1.0]

To resume an interrupted run: run the exact same command again. Scenes that already
rendered (in full or in part) are detected and skipped/resumed automatically; only a
scene that failed outright, or was never reached, actually re-renders.

If ANY scene fails, this script still renders every other scene (so one bad scene does
not block seeing the rest), then exits non-zero and skips the assemble/mix phase (an
incomplete set of segments cannot honestly be assembled into a final cut). Re-running
after fixing the cause only re-attempts the scene(s) that failed.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent.parent
SCENES_DIR = ENGINE_DIR / "scenes"
RENDER_DIR = ENGINE_DIR / "render"
AUDIO_DIR = ENGINE_DIR / "audio"


def log(msg: str) -> None:
    print(f"[run_production] {msg}", flush=True)


def _run(cmd: list, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _echo(r) -> None:
    if r.stdout:
        sys.stdout.write(r.stdout)
        if not r.stdout.endswith("\n"):
            sys.stdout.write("\n")


def newer_than(output: Path, *inputs: "Path | None") -> bool:
    """True iff `output` exists and is at least as new as every real input given."""
    if not output.exists():
        return False
    out_mtime = output.stat().st_mtime
    for inp in inputs:
        if inp is None:
            continue
        inp = Path(inp)
        if not inp.exists() or inp.stat().st_mtime > out_mtime:
            return False
    return True


def load_status(work_dir: Path) -> dict:
    status_path = work_dir / "checkpoint.json"
    if status_path.exists():
        try:
            return json.loads(status_path.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return {"scenes": {}, "assemble": None, "mix": None}


def write_status(work_dir: Path, status: dict) -> None:
    (work_dir / "checkpoint.json").write_text(json.dumps(status, indent=2))


def build_scene_html(scene: dict, work_dir: Path) -> Path:
    scene_id = scene["id"]
    params_path = work_dir / "params" / f"{scene_id}.json"
    params_path.parent.mkdir(parents=True, exist_ok=True)
    params_path.write_text(json.dumps(scene["params"]))

    html_path = work_dir / "html" / f"{scene_id}.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    r = _run(["node", str(SCENES_DIR / "build_page.mjs"), scene["type"], str(params_path), str(html_path)])
    if r.returncode != 0:
        raise RuntimeError(f"build_page.mjs failed for scene {scene_id}: {(r.stderr or r.stdout).strip()}")
    return html_path


def capture_scene(html_path: Path, out_mp4: Path, fps: int, size: str, encoder: str, chunk_seconds: float) -> None:
    cmd = [
        "node", str(RENDER_DIR / "capture.mjs"), str(html_path), str(out_mp4),
        "--fps", str(fps), "--size", size, "--encoder", encoder, "--chunk-seconds", str(chunk_seconds),
    ]
    r = _run(cmd)
    _echo(r)
    if r.returncode != 0:
        raise RuntimeError(f"capture.mjs failed for {html_path.name}: {(r.stderr or r.stdout).strip()}")


def render_scenes(plan: dict, work_dir: Path, fps: int, size: str, encoder: str, chunk_seconds: float,
                   status: dict) -> "tuple[list[Path], dict[str, str]]":
    scene_outputs: list[Path] = []
    failures: dict[str, str] = {}
    scenes = plan["scenes"]
    for i, scene in enumerate(scenes):
        scene_id = scene["id"]
        out_mp4 = work_dir / "scenes" / f"{scene_id}.mp4"
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        log(f"scene {i + 1}/{len(scenes)} '{scene_id}' ({scene['type']}): building + capturing")
        t0 = time.time()
        try:
            html_path = build_scene_html(scene, work_dir)
            capture_scene(html_path, out_mp4, fps, size, encoder, chunk_seconds)
        except Exception as e:  # noqa: BLE001 -- one bad scene must not stop the others
            failures[scene_id] = str(e)
            status["scenes"][scene_id] = {"ok": False, "error": str(e)}
            write_status(work_dir, status)
            log(f"scene {scene_id} FAILED: {e}")
            continue
        status["scenes"][scene_id] = {"ok": True, "seconds": round(time.time() - t0, 1)}
        write_status(work_dir, status)
        scene_outputs.append(out_mp4)
    return scene_outputs, failures


def assemble(scene_outputs: "list[Path]", work_dir: Path, status: dict) -> Path:
    silent_cut = work_dir / "silent_cut.mp4"

    # Staleness is judged only against the real scene segment files, never against the
    # segments-list file below: that list is rewritten on every invocation (its content
    # is always the same for an unchanged plan, but fs.write_text() always bumps its
    # mtime), which would otherwise make silent_cut.mp4 look stale on every single resume
    # -- the exact same mtime-vs-regenerated-but-unchanged-file trap capture.mjs's own
    # content-hash fix (Task #35) addresses for scene HTML.
    if newer_than(silent_cut, *scene_outputs):
        log(f"assemble: {silent_cut.name} already up to date (resumed, skipping)")
        status["assemble"] = "skipped (already up to date)"
        write_status(work_dir, status)
        return silent_cut

    list_file = work_dir / "segments.txt"
    list_file.write_text("\n".join(str(p) for p in scene_outputs) + "\n")
    log(f"assemble: joining {len(scene_outputs)} scene segment(s) -> {silent_cut.name}")
    r = _run(["node", str(RENDER_DIR / "assemble.mjs"), str(list_file), str(silent_cut)])
    _echo(r)
    if r.returncode != 0:
        status["assemble"] = f"failed: {(r.stderr or r.stdout).strip()}"
        write_status(work_dir, status)
        raise RuntimeError(f"assemble.mjs failed: {(r.stderr or r.stdout).strip()}")
    status["assemble"] = "done"
    write_status(work_dir, status)
    return silent_cut


def mix_audio(silent_cut: Path, out_path: Path, narration: "str | None", music: "str | None",
              sfx: "str | None", target_lufs: float, target_tp: float, status: dict, work_dir: Path) -> Path:
    inputs = [silent_cut] + [Path(p) for p in (narration, music, sfx) if p]
    if newer_than(out_path, *inputs):
        log(f"mix: {out_path.name} already up to date (resumed, skipping)")
        status["mix"] = "skipped (already up to date)"
        write_status(work_dir, status)
        return out_path

    cmd = [
        "python3", str(AUDIO_DIR / "mix.py"), "--video", str(silent_cut), "--out", str(out_path),
        "--target-lufs", str(target_lufs), "--target-tp", str(target_tp),
    ]
    if narration:
        cmd += ["--narration", str(narration)]
    if music:
        cmd += ["--music", str(music)]
    if sfx:
        cmd += ["--sfx", str(sfx)]
    r = _run(cmd)
    _echo(r)
    if r.returncode != 0:
        status["mix"] = f"failed: {(r.stderr or r.stdout).strip()}"
        write_status(work_dir, status)
        raise RuntimeError(f"mix.py failed: {(r.stderr or r.stdout).strip()}")
    status["mix"] = "done"
    write_status(work_dir, status)
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene-plan", required=True, help="path to scene_plan.json")
    ap.add_argument("--work-dir", required=True, help="scratch directory for intermediate per-scene renders")
    ap.add_argument("--out", required=True, help="final output mp4")
    ap.add_argument("--fps", type=int, default=None, help="default: scene_plan.json's own fps")
    ap.add_argument("--size", default=None, help="WxH; default: scene_plan.json's own size")
    ap.add_argument("--encoder", default="libx264", choices=["libx264", "h264_nvenc"])
    ap.add_argument("--chunk-seconds", type=float, default=10.0,
                     help="per-scene checkpoint granularity in capture.mjs; see its module docstring")
    ap.add_argument("--narration", help="narration WAV for the final mix")
    ap.add_argument("--music", help="music bed WAV for the final mix")
    ap.add_argument("--sfx", help="JSON file of one-shot SFX events for the final mix")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--target-tp", type=float, default=-1.0)
    args = ap.parse_args()

    plan_path = Path(args.scene_plan)
    if not plan_path.exists():
        print(f"run_production.py: error: scene plan not found: {plan_path}", file=sys.stderr)
        sys.exit(1)
    plan = json.loads(plan_path.read_text())

    fps = args.fps or plan.get("fps", 30)
    size = args.size or plan.get("size", "1920x1080")

    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    status = load_status(work_dir)

    n_scenes = len(plan["scenes"])
    log(f"plan: '{plan.get('title', plan_path.name)}' -- {n_scenes} scene(s), fps={fps} size={size} "
        f"encoder={args.encoder} chunk_seconds={args.chunk_seconds}")

    t_start = time.time()
    scene_outputs, failures = render_scenes(plan, work_dir, fps, size, args.encoder, args.chunk_seconds, status)

    if failures:
        log(f"{len(failures)}/{n_scenes} scene(s) FAILED; {len(scene_outputs)}/{n_scenes} succeeded:")
        for scene_id, err in failures.items():
            log(f"  - {scene_id}: {err}")
        log("skipping assemble/mix: an incomplete set of segments cannot be honestly assembled. "
            "Fix the cause and re-run this exact command -- already-rendered scenes will be skipped.")
        sys.exit(1)

    silent_cut = assemble(scene_outputs, work_dir, status)
    final_out = mix_audio(silent_cut, Path(args.out), args.narration, args.music, args.sfx,
                           args.target_lufs, args.target_tp, status, work_dir)

    log(f"done: {final_out} ({n_scenes} scenes, {time.time() - t_start:.1f}s total this invocation)")


if __name__ == "__main__":
    main()

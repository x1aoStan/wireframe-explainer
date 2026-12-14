"""Render a scene in this project. Paths on the command line are relative to the caller."""

import argparse, json, os, shutil, subprocess as sp, sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / ".deps"))
import shot


def probe(path):
    streams = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(path)]
        )
    )["streams"]
    return {s["codec_type"]: s for s in reversed(streams)}


def audit(path, expected=None):
    streams = probe(path)
    v = streams["video"]
    fps = Fraction(v["avg_frame_rate"])
    n = int(v["nb_frames"])
    seconds = float(v["duration"])
    info = (v["width"], v["height"], fps, n, "audio" in streams)
    print(
        path,
        info[0],
        info[1],
        str(fps),
        "fps,",
        n,
        "frames,",
        seconds,
        "s, audio:",
        info[4],
        flush=True,
    )
    if expected is not None and info != expected:
        raise ValueError(f"Expected {expected}, got {info}")
    if abs(seconds - n / float(fps)) > 0.01:
        raise ValueError("Frame duration mismatch")
    if "audio" in streams and abs(float(streams["audio"]["duration"]) - seconds) > 0.08:
        raise ValueError("Audio duration mismatch")
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
        check=True,
    )


def check():
    import moderngl, numpy, scipy
    from typeface import font

    print(
        "Python",
        sys.version.split()[0],
        "NumPy",
        numpy.__version__,
        "SciPy",
        scipy.__version__,
    )
    for name in ["ffmpeg", "ffprobe"]:
        if not shutil.which(name):
            raise SystemExit("Missing " + name)
    if b"libx264 " not in sp.check_output(["ffmpeg", "-v", "error", "-encoders"]):
        raise SystemExit("Missing libx264")
    try:
        print("Font:", font(34).path)
    except (FileNotFoundError, OSError) as err:
        print("For Chinese text, set WIRE_FONT to a supported font:", err)
    ctx = moderngl.create_standalone_context(require=430)
    print("GPU:", ctx.info["GL_RENDERER"], "OpenGL", ctx.version_code)
    ctx.release()


def safe(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Choose a new output path: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load():
    os.chdir(HERE)
    gen = HERE / "mountains.py"
    cache = HERE / "height.npy"
    if gen.exists() and (
        not cache.exists()
        or cache.stat().st_mtime
        < max(gen.stat().st_mtime, (HERE / "scene.py").stat().st_mtime)
    ):
        sp.run(
            [sys.executable, "-B", str(gen)],
            check=True,
            env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
        )
    import film

    return film


def preview(args):
    from PIL import Image

    times = args.times or shot.SAMPLES
    if not all(0 <= x < shot.SECONDS for x in times):
        raise ValueError("Use scene times from 0 up to SECONDS (exclusive)")
    folder = args.out.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    film = load()
    for t in times:
        pix = film.frame(t)
        if args.clean:
            pix = film.result(0)
        rgb = Image.frombytes("RGB", (film.W, film.H), pix).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )
        path = safe(folder / f"{t:07.3f}{'-clean' if args.clean else ''}.png")
        rgb.save(path)
        print(path)


def movie(args):
    fps = args.fps or shot.FPS
    duration = args.duration if args.duration is not None else shot.SECONDS
    n = round(fps * duration)
    if fps <= 0 or n < 1 or abs(n - fps * duration) > 1e-6 or args.audio_start < 0:
        raise ValueError(
            "Use positive fps and duration with a whole number of frames and a nonnegative audio offset"
        )
    audio = args.audio.resolve(strict=True) if args.audio else None
    if audio and "audio" not in probe(audio):
        raise ValueError("Input has no audio")
    if audio and args.audio_start >= float(
        probe(audio)["audio"].get("duration", "inf")
    ):
        raise ValueError("Audio offset is outside source")
    dest = args.out.resolve()
    paths = [safe(dest / "final.mp4")]
    if args.clean:
        paths.append(safe(dest / "clean.mp4"))
    film = load()
    w, h = film.W, film.H
    with TemporaryDirectory(dir=dest) as temp:
        pipes = []
        try:
            for i, path in enumerate(paths):
                cmd = [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-n",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{w}x{h}",
                    "-framerate",
                    str(fps),
                    "-i",
                    "-",
                ]
                if i == 0 and audio:
                    fade = min(duration / 4, 0.45)
                    cmd += [
                        "-ss",
                        str(args.audio_start),
                        "-i",
                        str(audio),
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-af",
                        f"apad,afade=t=out:st={duration - fade}:d={fade}",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "224k",
                    ]
                cmd += [
                    "-t",
                    str(duration),
                    "-vf",
                    "vflip,scale=out_color_matrix=bt709,format=yuv420p",
                    "-colorspace",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "5",
                    "-preset",
                    "fast",
                    "-crf",
                    "14",
                    "-movflags",
                    "+faststart",
                    str(Path(temp) / path.name),
                ]
                pipes.append(sp.Popen(cmd, stdin=sp.PIPE))
            for index in range(n):
                pixels = film.frame(index * shot.SECONDS / n)
                pipes[0].stdin.write(pixels)
                if args.clean:
                    pipes[1].stdin.write(film.result(0))
                if index % fps == 0:
                    print(index, "/", n, flush=True)
            for proc in pipes:
                proc.stdin.close()
            for proc in pipes:
                if proc.wait():
                    raise RuntimeError("FFmpeg failed")
        finally:
            for proc in pipes:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        for i, path in enumerate(paths):
            audit(
                Path(temp) / path.name, (w, h, Fraction(fps), n, bool(i == 0 and audio))
            )
        for path in paths:
            (Path(temp) / path.name).rename(path)


def compare(args):
    ref = args.reference.resolve(strict=True)
    clip = args.final.resolve(strict=True)
    meta = probe(clip)
    src = probe(ref)["video"]
    vid = meta["video"]
    duration = float(vid["duration"])
    if (
        args.start < 0
        or args.start + duration > float(src.get("duration", "inf")) + 0.002
    ):
        raise ValueError("Reference window is shorter than the rendered movie")
    out = safe(args.output.resolve())
    fps = args.fps
    w = 2 * round(360 * vid["width"] / vid["height"])
    scale = f"setpts=PTS-STARTPTS,fps={fps},scale={w}:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:720:(ow-iw)/2:(oh-ih)/2,setsar=1"
    graph = f"[0:v]{scale}[a];[1:v]{scale}[b];[a][b]hstack=shortest=1[v]"
    with TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / "side.mp4"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-ss",
                str(args.start),
                "-i",
                str(ref),
                "-i",
                str(clip),
                "-filter_complex",
                graph,
                "-map",
                "[v]",
                "-map",
                "1:a:0?",
                "-t",
                str(duration),
                "-c:a",
                "copy",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "fast",
                "-crf",
                "15",
                "-movflags",
                "+faststart",
                str(path),
            ],
            check=True,
        )
        audit(path, (2 * w, 720, Fraction(fps), round(fps * duration), "audio" in meta))
        path.rename(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    p = sub.add_parser("preview")
    p.add_argument("times", nargs="*", type=float)
    p.add_argument("--out", type=Path, default=Path("proof"))
    p.add_argument("--clean", action="store_true")
    p = sub.add_parser("movie")
    p.add_argument("--out", type=Path, default=Path("delivery"))
    p.add_argument("--fps", type=int, choices=[24, 25, 30, 48, 50, 60])
    p.add_argument(
        "--duration",
        type=float,
        help="Retime all visual events uniformly. Audio is not time-stretched.",
    )
    p.add_argument(
        "--clean", action="store_true", help="Also export a silent text-free master"
    )
    p.add_argument("--audio", type=Path)
    p.add_argument("--audio-start", type=float, default=0.0)
    p = sub.add_parser("audit")
    p.add_argument("files", nargs="+", type=Path)
    p = sub.add_parser("compare")
    p.add_argument("reference", type=Path)
    p.add_argument("final", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--fps", type=int, default=30, choices=[24, 25, 30, 48, 50, 60])
    args = cli.parse_args()
    if args.command == "check":
        check()
    elif args.command == "audit":
        for f in args.files:
            audit(f)
    elif args.command == "preview":
        preview(args)
    elif args.command == "movie":
        movie(args)
    else:
        compare(args)

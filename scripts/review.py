"""Contact sheets and temporal diagnostics for a rendered movie. Needs FFmpeg, Pillow and NumPy."""

import argparse
import json
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / ".deps"))
import numpy as np
from PIL import Image, ImageDraw


def metadata(path):
    info = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    rate = float(Fraction(v["avg_frame_rate"]))
    if rate <= 0:
        raise ValueError("Missing average frame rate.")
    return v, a, rate


def decode(path, w, h, selection=None):
    color = selection is not None
    prefix = ""
    if color:
        prefix = (
            "select='"
            + "+".join("eq(n," + str(i) + ")" for i in sorted(selection))
            + "',"
        )
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-vf",
        prefix + f"scale={w}:{h}:flags=area",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24" if color else "gray",
        "-f",
        "rawvideo",
        "-",
    ]
    need = w * h * (3 if color else 1)
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        while True:
            b = p.stdout.read(need)
            if not b:
                break
            if len(b) != need:
                raise RuntimeError("Partial raw frame.")
            yield (
                Image.frombytes("RGB", (w, h), b)
                if color
                else np.frombuffer(b, np.uint8).reshape(h, w)
            )
        if p.wait():
            raise RuntimeError("Decoding failed.")


def analyze(path, aspect):
    # Accumulate scalar diagnostics, never a full movie in memory.
    w, h = (
        (320, max(16, round(20 / aspect) * 16))
        if aspect >= 1
        else (max(16, round(20 * aspect) * 16), 320)
    )
    prev = before = None
    rows = []
    for frame in decode(path, w, h):
        now = frame.astype("f4")
        delta = 0 if prev is None else np.abs(now - prev).mean()
        if before is not None:
            rows[-1][2] = np.abs(2 * prev - now - before).mean()
        # A very bright local patch can be missed by whole-frame means.
        hot = now.reshape(h // 16, 16, w // 16, 16).mean(axis=(1, 3)).max()
        rows.append([now.mean(), delta, 0, hot, (now >= 248).mean()])
        before, prev = prev, now
    if not rows:
        raise ValueError("No decodable frames.")
    return np.array(rows, dtype=float).T


def candidates(data, fps, requested):
    lum, delta, accel, hot, white = data
    n = len(lum)
    chosen = {}
    for sec in requested:
        if not 0 <= sec < n / fps:
            raise ValueError("Requested review time outside movie: " + str(sec))
        chosen[min(n - 1, round(sec * fps))] = "cue"
    radius = max(2, round(0.18 * fps))
    # Select independent windows. A scene cut, intended flash or static hold may be correct.
    for name, trace in [
        ("luma", np.abs(np.diff(lum, prepend=lum[0]))),
        ("motion", delta),
        ("impulse", accel),
        ("local", np.abs(np.diff(hot, prepend=hot[0]))),
        ("bright", white),
        ("motion2", delta),
    ]:
        scores = trace.copy()
        for i in chosen:
            scores[max(0, i - radius) : i + radius + 1] = -1
        i = int(np.argmax(scores))
        if scores[i] > 0:
            chosen[i] = name
    if not chosen:
        chosen[n // 2] = "still"
    return chosen


def sheet(path, rows, frames, fps):
    w, h = next(iter(frames.values())).size
    canvas = Image.new(
        "RGB",
        ((w + 2) * max(len(r[1]) for r in rows), (h + 22) * len(rows)),
        (9, 14, 22),
    )
    draw = ImageDraw.Draw(canvas)
    for y, (label, ids) in enumerate(rows):
        for x, i in enumerate(ids):
            left, top = x * (w + 2), y * (h + 22)
            canvas.paste(frames[i], (left, top))
            draw.text(
                (left + 4, top + h + 3),
                f"{label}   #{i}   {i / fps:.3f}s",
                fill=(222, 232, 245),
            )
    canvas.save(path, quality=93, subsampling=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--at", type=float, nargs="*", default=[])
    a = p.parse_args()
    if a.out.exists() or len(a.at) > 12:
        p.error("Choose a new output directory and at most 12 cue times.")
    path = a.movie.resolve(strict=True)
    v, audio, fps = metadata(path)
    aspect = v["width"] / v["height"]
    data = analyze(path, aspect)
    n = data.shape[1]
    events = candidates(data, fps, a.at)
    marks = list(dict.fromkeys(np.linspace(0, n - 1, 12).round().astype(int).tolist()))
    columns = 4 if aspect < 1 else 3
    overview = [
        ("story", marks[j : j + columns]) for j in range(0, len(marks), columns)
    ]
    windows = [
        (label, [max(0, min(n - 1, i + k)) for k in (-2, -1, 0, 1, 2)])
        for i, label in sorted(events.items())
    ]
    ids = sorted({i for _, indices in overview + windows for i in indices})
    w, h = (
        (384, max(2, round(384 / aspect)))
        if aspect >= 1
        else (max(2, round(384 * aspect)), 384)
    )
    frames = dict(zip(ids, decode(path, w, h, ids), strict=True))
    a.out.mkdir(parents=True)
    sheet(a.out / "overview.jpg", overview, frames, fps)
    sheet(a.out / "neighbors.jpg", windows, frames, fps)
    stats = {
        "width": v["width"],
        "height": v["height"],
        "frames": n,
        "fps": fps,
        "video_seconds": v.get("duration"),
        "audio_seconds": [s.get("duration") for s in audio],
        "audio_tracks": len(audio),
        "same_small_frame_pairs": int((data[1, 1:] == 0).sum()),
        "notes": "Indices are zero-based. Times use average fps. Candidates require visual review.",
        "events": [
            {
                "frame": i,
                "seconds": round(i / fps, 5),
                "reason": label,
                "luma": round(data[0, i], 3),
                "mean_delta": round(data[1, i], 3),
                "white_fraction": round(data[4, i], 6),
            }
            for i, label in sorted(events.items())
        ],
    }
    report = json.dumps(stats, indent=2)
    (a.out / "review.json").write_text(report, encoding="utf8")
    print(report)


if __name__ == "__main__":
    main()

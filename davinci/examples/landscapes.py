"""Generate two original, silent 24 fps fixtures for the Resolve cut test on macOS."""
import math
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, HORIZON = 1080, 1920, 1210
OUT = Path(__file__).resolve().parents[1] / "output" / "sources"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/"


def frame(day, i):
    t = i / 24
    rng = np.random.default_rng(42)
    sky, mist, ink, sun = (
        ("#f49b72", "#ffe4a8", "#632b34", "#fffde6") if day else
        ("#0b1740", "#70b8cb", "#081e3a", "#fff3cf")
    )
    im = Image.linear_gradient("L").resize((W, HORIZON))
    scene = Image.new("RGB", (W, H), ink)
    scene.paste(Image.composite(Image.new("RGB", im.size, mist), Image.new("RGB", im.size, sky), im))
    draw = ImageDraw.Draw(scene)
    if not day:
        for x, y, phase in rng.random((220, 3)):
            r = 0.9 + 0.8 * math.sin(t * 2 + phase * 6)
            draw.circle((x * W, y * 820), r, fill="#ffffff")
    cy = (975 - t * 65) if day else (795 + t * 44)
    draw.circle((W / 2, cy), 178, fill=sun)
    for layer in range(5):
        x = np.arange(W)
        u = x + (1 + layer) * 7 * t * (1 if day else -1)
        y = 1010 + 51 * layer - abs(x - W / 2) * 0.24
        for period in (350, 148, 57, 21, 9, 3, 1):
            y += period ** 0.76 * np.sin(u / period + rng.uniform(0, 6.28))
        color = Image.blend(Image.new("RGB", (1, 1), mist), Image.new("RGB", (1, 1), ink),
                            0.27 + layer * 0.175).getpixel((0, 0))
        draw.polygon([(0, HORIZON), *zip(x.tolist(), y.tolist()), (W, HORIZON)], fill=color)
    water = np.asarray(scene)[HORIZON - 1:HORIZON - 1 - (H - HORIZON):-1].copy()
    for j, phase in enumerate(rng.random(len(water))):
        shift = (5 + j / 8) * math.sin(phase * 9 + t * 3 + j / 8)
        water[j] = np.roll(water[j], round(shift), axis=0)
    scene.paste(Image.blend(Image.fromarray(water), Image.new("RGB", (W, len(water)), ink), .32),
                (0, HORIZON))
    text = ink if day else sun
    draw.text((540, 323), "初  晴" if day else "夜  潮", fill=text, anchor="mm",
              font=ImageFont.truetype(FONT + "Supplemental/Songti.ttc", 135))
    draw.text((540, 466), "F I R S T    L I G H T" if day else "N I G H T    T I D E",
              fill=text, anchor="mm", font=ImageFont.truetype(FONT + "Avenir Next.ttc", 29))
    return scene


if __name__ == "__main__":
    for day, name, frames in [(False, "night", 60), (True, "dawn", 84)]:
        path = OUT / (name + ".mp4")
        if path.exists():
            raise SystemExit(f"Refusing to overwrite {path}")
        with subprocess.Popen([os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-n",
                               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "15",
                               "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE) as proc:
            for i in range(frames):
                proc.stdin.write(frame(day, i).tobytes())
        if proc.returncode:
            raise SystemExit(proc.returncode)
        print(path)

"""Run a 48 + 72 frame, video-only Resolve Studio integration test on macOS."""
import sys
from pathlib import Path

from edit import FORMAT, OUTPUT, require, run


def main(args):
    require(len(args) in (0, 2), "用法 python3 davinci/phase1.py [第一段.mp4 第二段.mp4]")
    paths = [Path(p).expanduser().resolve(strict=True) for p in
             (args or [OUTPUT / "sources" / name for name in ("night.mp4", "dawn.mp4")])]
    require(all(p.is_file() for p in paths) and not paths[0].samefile(paths[1]), "需要两个不同视频文件")
    run({"output": {**FORMAT, "frames": 120},
         "assets": {"first": str(paths[0]), "second": str(paths[1])},
         "video": [{"asset": "first", "in": 0, "out": 48, "at": 0},
                   {"asset": "second", "in": 0, "out": 72, "at": 48}]}, Path.cwd())


if __name__ == "__main__":
    main(sys.argv[1:])

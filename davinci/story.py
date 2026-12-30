"""Turn a Chinese title and copy into independent Remotion shots and a Resolve edit."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from uuid import uuid4

from edit import FORMAT, OUTPUT, render_motion, require, run
from selection import STYLES, select, write_review

FPS = FORMAT["fps"]
SCENES = {"beacon": "灯塔|航标", "boat": "纸船|帆船", "dawn": "日出|朝阳|天亮",
          "moon": "月亮|月光|海面", "abstract": "抽象"}


def storyboard(text):
    lines = text.strip().splitlines()
    require(len(lines) > 1 and 0 < len(lines[0].strip()) <= 16, "第一行写主题（最多 16 字），其余行写文案")
    title = lines[0].strip()
    shots = []
    for line in lines[1:]:
        line = line.strip()
        tag = re.match(r"^\[([a-z]+)(?::([a-z0-9_,]+))?\]", line)
        require(tag or not line.startswith("["), f"画面标签格式错误 {line}")
        if tag:
            require(tag[1] in SCENES or tag[1] in ("visual", "real"), f"未知画面 {tag[1]}")
            require(not tag[2] or tag[1] == "visual" and all(tag[2].split(",")), "视觉标签请用 [visual:tag,tag]")
            line = line[tag.end():].strip()
        for sentence in re.split(r"(?<=[。！？!?])", line):
            sentence = sentence.strip()
            if sentence:
                scene = tag[1] if tag else next((k for k, v in SCENES.items() if re.search(v, sentence)), "visual")
                shots.append({"scene": scene, "text": sentence})
                if tag and tag[2]:
                    shots[-1]["tags"] = sorted(set(tag[2].split(",")))
    require(shots, "缺少文案")
    return title, shots


def captions(text, start, end):
    # Resolve's default Chinese font clips long lines in portrait exports.
    parts = []
    for phrase in text.split("|"):
        phrase = phrase.strip()
        require(phrase, "字幕断句标记两侧都需要文字")
        while len(phrase) > 9:
            cuts = [m.end() for m in re.finditer(r"[，、；, ]", phrase[:9]) if m.end() >= 3]
            cut = cuts[-1] if cuts else (len(phrase) // 2 if len(phrase) <= 12 else 9)
            parts.append(phrase[:cut].strip())
            phrase = phrase[cut:].lstrip()
        if phrase:
            parts.append(phrase)
    total = sum(map(len, parts))
    used = 0
    at = start
    for part in parts:
        used += len(part)
        stop = start + round((end-start) * used / total)
        require(stop > at, "字幕数量超过可用帧数")
        yield {"start": at, "end": stop, "text": part}
        at = stop


def wave_frames(path, voice=False):
    with wave.open(str(path)) as wav:
        require(wav.getframerate() == 48000 and wav.getsampwidth() == 2 and wav.getnchannels() in (1, 2),
                f"需要 48 kHz、16 位单声道或立体声 PCM WAV {path}")
        count, tail = divmod(wav.getnframes(), 48000 // FPS)
        require(count > 0 and not tail, f"请在 WAV 末尾补静音至整帧，每帧 2000 个采样 {path}")
        if voice:
            require(any(any(chunk) for chunk in iter(lambda: wav.readframes(48000), b"")), "旁白全为静音")
        return count


def milliseconds(stamp):
    match = re.fullmatch(r"(\d{2}):([0-5]\d):([0-5]\d),(\d{3})", stamp)
    require(match, f"SRT 时间格式错误 {stamp}")
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def spoken(text):
    return re.sub(r"[，。！？、；：,.!?;:「」“”\s|]", "", text)


def timing(shots, frames=None, srt=None):
    cuts = [0]
    cues = []
    if frames is None:
        for shot in shots:
            end = cuts[-1] + max(2 * FPS, len(shot["text"]) * 6 + 12)
            cues.extend(captions(shot["text"], cuts[-1] + 3, end - 3))
            cuts.append(end)
        return cuts, cues

    require(srt, "有旁白时需要听校过的 SRT")
    previous = index = 0
    remaining = ""
    for n, block in enumerate(re.split(r"\n[ \t]*\n+", srt.strip()), 1):
        lines = block.splitlines()
        require(len(lines) == 3 and lines[0].strip().isdigit(), f"SRT 第 {n} 条需要编号、时间和单行文字")
        times = lines[1].split("-->")
        require(len(times) == 2, f"SRT 第 {n} 条缺少时间范围")
        start, end = [milliseconds(t.strip()) for t in times]
        require(previous <= start < end and end * FPS <= frames * 1000, f"SRT 第 {n} 条重叠、倒序或越界")
        previous = end
        a, b = [(t * FPS + 500) // 1000 for t in (start, end)]
        require(b > a, f"SRT 第 {n} 条不足一帧")
        text = lines[2].strip()
        words = spoken(text)
        require(words and len(text) <= 9 and "|" not in text, f"SRT 第 {n} 条需为 1–9 字的可读字幕")
        if not remaining:
            require(index < len(shots), f"SRT 第 {n} 条超出文案")
            if cues:
                cuts.append((cues[-1]["end"] + a) // 2)
            remaining = spoken(shots[index]["text"])
            index += 1
        require(remaining.startswith(words), f"SRT 第 {n} 条与 U{index:02} 文案不符或跨镜头")
        remaining = remaining[len(words):]
        cues.append({"start": a, "end": b, "text": text})
    require(not remaining and index == len(shots), "SRT 未覆盖全部文案")
    return [*cuts, frames], cues


def prepare(text, voice, ambience, folder, footage=None, srt=None, library=None, style=None):
    title, shots = storyboard(text)
    if footage is not None:
        require(footage.is_dir(), f"找不到已有镜头目录 {footage}")
    require(voice or not srt, "--srt 需配合 --voice")
    source = None
    if voice:
        srt = srt or voice.with_suffix(".srt")
        require(srt.is_file(), f"请听校旁白并提供同名字幕或指定 --srt，找不到 {srt}")
        source = srt.read_text(encoding="utf-8-sig")
    cuts, cues = timing(shots, wave_frames(voice, True) if voice else None, source)
    frames = cuts[-1]
    plan = {"theme": title, "output": {**FORMAT, "frames": frames}, "assets": {},
            "video": [], "audio": [], "subtitles": cues}
    if ambience:
        require(wave_frames(ambience) >= frames, f"环境声短于成片 {frames} 帧")
    for key, path in [("voice", voice), ("ambience", ambience)]:
        if path:
            plan["assets"][key] = str(path.resolve())
            plan["audio"].append({"track": f"A{len(plan['audio'])+1}", "asset": key,
                                  "in": 0, "out": frames, "at": 0})
    production = folder / "production"
    folder.mkdir(parents=True, exist_ok=False)
    production.mkdir()
    script = "".join(s["text"].replace("|", "") for s in shots)
    (production / "narration.txt").write_text(script + "\n", encoding="utf-8")
    if source:
        (production / "narration.srt").write_text(source, encoding="utf-8")
    for i, (shot, start, end) in enumerate(zip(shots, cuts, cuts[1:])):
        shot.update(title=title, index=i, frames=end-start, utterance=f"U{i+1:02}")
        if style:
            shot["style"] = style
        if footage:
            for ext in (["mp4"] if shot["scene"] == "real" else ["mp4", "png", "jpg", "jpeg"]):
                path = footage / f"shot-{i+1:02}.{ext}"
                if path.is_file():
                    shot["source" if ext == "mp4" else "image"] = str(path.resolve())
                    break
    write_review(production, library, select(shots, library))
    for i, (shot, start, end) in enumerate(zip(shots, cuts, cuts[1:])):
        key = f"shot-{i+1:02d}"
        filename = key + ".mp4"
        offset = shot.get("source_start", 0)
        plan["assets"][key] = shot.get("source", filename)
        plan["video"].append({"asset": key, "in": offset, "out": offset+end-start, "at": start,
                              "purpose": shot["scene"]})
    for name, data in [("shots", shots), ("edit", plan)]:
        (folder / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return shots, plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--srt", type=Path, help="听校过的单行字幕，默认使用旁白同名 .srt")
    parser.add_argument("--ambience", type=Path)
    parser.add_argument("--footage", type=Path, help="复用目录中已有的 shot-01.mp4 等镜头")
    parser.add_argument("--library", type=Path, help="用本机 Vision 索引 index.json 匹配镜头")
    parser.add_argument("--style", choices=STYLES, help="补图构图和静图运镜风格")
    parser.add_argument("--plan-only", action="store_true", help="只生成分镜和清单，不启动渲染或 Resolve")
    args = parser.parse_args()
    folder = OUTPUT / ("story_" + uuid4().hex[:8])
    shots, plan = prepare(args.brief.read_text(encoding="utf-8"), args.voice, args.ambience,
                          folder, args.footage, args.srt, args.library, args.style)
    print(folder / "edit.json", flush=True)
    missing = [s["missing"] for s in shots if "missing" in s]
    if missing:
        print("待补素材", *missing, folder / "production/selection.json", flush=True)
        require(args.plan_only, "请按清单补齐素材并用 --footage 指定目录")
    if args.plan_only:
        return
    for shot, row in zip(shots, plan["video"]):
        if "source" in shot:
            continue
        target = folder / plan["assets"][row["asset"]]
        public = None
        if "image" in shot:
            public = folder / "images"
            public.mkdir(exist_ok=True)
            image = Path(shot["image"])
            name = target.stem + image.suffix.lower()
            shutil.copyfile(image, public / name)
            shot = {**shot, "image": name}
        render_motion("Shot", target, shot, public)
    run(plan, folder)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, wave.Error, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

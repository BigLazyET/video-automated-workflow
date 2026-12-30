"""Assemble an explicit 24 fps edit plan in a dedicated Resolve project."""
import argparse
import hashlib
import shutil
import re
import json
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

OUTPUT = Path(__file__).resolve().parent / "output"
MOTION = Path(__file__).resolve().parent / "motion"
FORMAT = {"width": 1080, "height": 1920, "fps": 24}
START_TC = "01:00:00:00"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def pilot_project(manager):
    current = manager.GetCurrentProject()
    require(manager.GetCurrentDatabase()["DbType"] == "Disk", "请使用本地项目库")
    if current:
        require(not current.IsRenderingInProgress(), "请等待当前任务渲染完毕")
        marker = OUTPUT / current.GetName() / "project.id"
        if (current.GetName().startswith("Codex_Pilot_") and marker.is_file()
                and marker.read_text().strip() == current.GetUniqueId()):
            return current
        root = current.GetMediaPool().GetRootFolder()
        require(current.GetName() == "Untitled Project" and current.GetTimelineCount() == 0
                and root.GetClipList() == [] and root.GetSubFolderList() == []
                and not current.GetRenderJobList(),
                "当前工程非空或有渲染任务。请先保存工作并打开空白 Untitled Project")
    name = "Codex_Pilot_" + uuid4().hex[:8]
    project = manager.CreateProject(name)
    require(project and project.GetName() == name, f"无法创建独立工程 {name}")
    print("工程", name, project.GetUniqueId(), flush=True)
    for key, value in [("timelineFrameRate", "24"), ("timelineResolutionWidth", "1080"),
                       ("timelineResolutionHeight", "1920")]:
        project.SetSetting(key, value)
        require(float(project.GetSetting(key)) == float(value), f"工程设置失败 {key}")
    (OUTPUT / name).mkdir(parents=True, exist_ok=False)
    (OUTPUT / name / "project.id").write_text(project.GetUniqueId())
    return project


def validate(plan, base, composition=None):
    require(isinstance(plan, dict) and not plan.get("example_only"), "请使用可执行清单，拒绝示意样例")
    require(not plan.keys() - {"theme", "output", "assets", "video", "audio", "subtitles"},
            "清单含不支持的字段，不能忽略效果或混音要求")
    spec = plan.get("output")
    require(isinstance(spec, dict) and type(spec.get("frames")) is int and spec["frames"] > 0
            and spec == {**FORMAT, "frames": spec["frames"]}, "需要 1080×1920、24 fps 和正整数 frames")
    assets = plan.get("assets")
    require(isinstance(assets, dict), "需要 assets 字典")
    if composition:
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*", composition)
                and assets.get("motion") == composition + ".mp4" and (base / "assets").is_dir(),
                "请检查合成名、motion 文件名和 assets 目录")
    paths = {}
    tracks = {}
    for kind, prefix in [("video", "V"), ("audio", "A")]:
        rows = plan.get(kind, [])
        require(isinstance(rows, list), f"{kind} 必须是数组")
        for row in rows:
            require(isinstance(row, dict) and not row.keys() -
                    {"asset", "track", "in", "out", "at", "id", "purpose", "zoom"}, f"镜头字段错误 {row}")
            track = row.get("track", prefix + "1")
            require(isinstance(track, str) and re.fullmatch(prefix + "[1-9][0-9]?", track),
                    f"轨道无效 {track}")
            key = row.get("asset")
            require(isinstance(key, str) and isinstance(assets.get(key), str), f"素材未定义 {key}")
            path = (base / assets[key]).resolve()
            generated = bool(composition) and key == "motion"
            require(generated or path.is_file(), f"素材不存在 {path}")
            paths[key] = path
            require(all(type(row.get(k)) is int for k in ("at", "in", "out"))
                    and 0 <= row["in"] < row["out"] and row["at"] >= 0, f"帧区间错误 {row}")
            if generated:
                require(track == "V1" and row["at"] == row["in"], "合成画面应按原时间放入 V1")
            if "zoom" in row:
                require(kind == "video" and type(row["zoom"]) in (int, float)
                        and 1 <= row["zoom"] <= 100, f"缩放无效 {row}")
            tracks.setdefault(track, []).append(row)
    require("V1" in tracks, "缺少主画面 V1")
    require(not composition or "motion" in paths, "未引用 motion 合成画面")
    for track, rows in tracks.items():
        rows.sort(key=lambda c: c["at"])
        end = 0
        for row in rows:
            require(row["at"] >= end, f"{track} 重叠 {row}")
            require(track != "V1" or row["at"] == end, f"V1 第 {end} 帧出现空隙")
            end = row["at"] + row["out"] - row["in"]
        require(end <= spec["frames"] and (track != "V1" or end == spec["frames"]),
                f"{track} 结束位置 {end} 与成片范围不符")
    cues = plan.get("subtitles", [])
    require(isinstance(cues, list), "字幕必须是按帧定时的数组")
    end = 0
    for cue in cues:
        require(isinstance(cue, dict) and cue.keys() == {"start", "end", "text"}
                and type(cue["start"]) is int and type(cue["end"]) is int
                and end <= cue["start"] < cue["end"] <= spec["frames"]
                and isinstance(cue["text"], str) and cue["text"].strip()
                and len(cue["text"].splitlines()) == 1, f"字幕区间或文本错误 {cue}")
        end = cue["end"]
    return paths, tracks, cues


def timestamp(frame):
    seconds, ms = divmod(round(frame * 1000 / 24), 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def add_subtitles(pool, timeline, directory, cues):
    path = directory / "preview.srt"
    path.write_text("".join(f"{n}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}\n\n"
                            for n, c in enumerate(cues, 1)), encoding="utf-8")
    imported = pool.ImportMedia([str(path)])
    require(imported and timeline.AddTrack("subtitle"), "无法创建字幕轨")
    start = timeline.GetStartFrame()
    require(pool.AppendToTimeline([{"mediaPoolItem": imported[0], "recordFrame": start,
                                    "trackIndex": 1}]), "无法写入字幕")


def verify_subtitles(timeline, cues):
    start = timeline.GetStartFrame()
    actual = [(i.GetStart() - start, i.GetDuration(), i.GetName())
              for i in timeline.GetItemListInTrack("subtitle", 1)]
    require(actual == [(c["start"], c["end"] - c["start"], c["text"]) for c in cues],
            f"字幕回读失败 {actual}")


def assemble(project, paths, tracks, frames, cues):
    require(float(project.GetSetting("timelineFrameRate")) == 24 and
            project.GetSetting("timelineResolutionWidth") == "1080" and
            project.GetSetting("timelineResolutionHeight") == "1920", "试剪工程规格已变更")
    pool = project.GetMediaPool()
    existing = {c.GetClipProperty("File Path"): c for c in pool.GetRootFolder().GetClipList()}
    clips = {}
    for key, path in paths.items():
        if str(path) not in existing:
            imported = pool.ImportMedia([str(path)])
            require(imported and len(imported) == 1, f"导入失败 {path}")
            existing[str(path)] = imported[0]
        clip = existing[str(path)]
        props = clip.GetClipProperty()
        require(Path(props["File Path"]).samefile(path) and float(props["FPS"] or 0) == 24,
                f"需要 24 fps 素材 {path}")
        length = props["Frames"]
        if not length:
            h, m, s, f = map(int, props["Duration"].split(":"))
            length = ((h * 60 + m) * 60 + s) * 24 + f
        clips[key] = (clip, props, int(length))
    for track, rows in tracks.items():
        for row in rows:
            _, props, length = clips[row["asset"]]
            codec = "Video Codec" if track.startswith("V") else "Audio Codec"
            require(props[codec] and row["out"] <= length, f"{track} 缺少对应媒体流或超出源范围 {row}")

    timeline = pool.CreateEmptyTimeline("Pilot_" + uuid4().hex[:8])
    require(timeline and project.SetCurrentTimeline(timeline), "无法激活试剪时间线")
    timeline.SetStartTimecode(START_TC)
    start = timeline.GetStartFrame()
    require(start == 86400, f"时间线起点异常 {start}")
    directory = OUTPUT / project.GetName() / timeline.GetName()
    directory.mkdir(parents=True, exist_ok=False)
    print(directory, flush=True)
    # Resolve 20.3 appends SRT at timeline end even when recordFrame is set.
    if cues:
        add_subtitles(pool, timeline, directory, cues)
    report = []
    for track, rows in tracks.items():
        video = track.startswith("V")
        kind, index = ("video" if video else "audio"), int(track[1:])
        for _ in range(timeline.GetTrackCount(kind), index):
            require(timeline.AddTrack(kind) if video else timeline.AddTrack(kind, "stereo"),
                    f"创建轨道失败 {track}")
        for row in rows:
            require(project.GetCurrentTimeline().GetUniqueId() == timeline.GetUniqueId(),
                    "当前时间线已切换，停止写入")
            clip = clips[row["asset"]][0]
            info = {"mediaPoolItem": clip, "startFrame": row["in"], "endFrame": row["out"],
                    "mediaType": 1 if video else 2, "trackIndex": index, "recordFrame": start + row["at"]}
            items = pool.AppendToTimeline([info])
            require(items and len(items) == 1, f"写入失败 {row}")
            if "zoom" in row:
                require(all(items[0].SetProperty(k, row["zoom"]) for k in ("ZoomX", "ZoomY")),
                        f"缩放失败 {row}")
    for track, rows in tracks.items():
        kind = "video" if track.startswith("V") else "audio"
        items = timeline.GetItemListInTrack(kind, int(track[1:]))
        require(len(items) == len(rows), f"{track} 片段数量不符")
        for row, item in zip(rows, items):
            key = row["asset"]
            media = item.GetMediaPoolItem().GetUniqueId()
            src, at, n = item.GetSourceStartFrame(), item.GetStart() - start, item.GetDuration()
            require((media, src, at, n) == (clips[key][0].GetUniqueId(), row["in"], row["at"],
                                          row["out"] - row["in"]), f"{track} 回读失败 {row} 实际 {src, at, n}")
            report.append(dict(track=track, path=str(paths[key]), media_id=media,
                               source_start=src, at=at, frames=n))
    if cues:
        verify_subtitles(timeline, cues)
    require(timeline.GetEndFrame() - start == frames, "时间线总帧数不符")
    return timeline, report, directory


def render(project, directory, audio, subtitles):
    require(project.SetCurrentRenderMode(1) and project.SetCurrentRenderFormatAndCodec("mp4", "H264"),
            "无法启用单文件 H.264 渲染")
    require(project.SetRenderSettings({"TargetDir": str(directory), "CustomName": "preview",
            "SelectAllFrames": True, "FormatWidth": 1080, "FormatHeight": 1920,
            "FrameRate": 24, "ExportVideo": True, "ExportAudio": audio,
            "ExportSubtitle": subtitles, "SubtitleFormat": "BurnIn"}), "无法配置渲染")
    job = project.AddRenderJob()
    require(job and project.StartRendering([job]), f"启动渲染失败 {job}")
    deadline = time.monotonic() + 180
    while project.IsRenderingInProgress():
        require(time.monotonic() < deadline, f"等待超时，请核对任务 {job}，不要重复提交")
        time.sleep(0.5)
    status = project.GetRenderJobStatus(job)
    video = directory / "preview.mp4"
    require(status["JobStatus"] in ("完成", "Complete", "Completed")
            and status["CompletionPercentage"] == 100 and video.is_file()
            and video.stat().st_size > 0, f"导出异常 {status} {video}")
    return job, status


def render_motion(name, target, props, public=None):
    extra = ["--public-dir=" + str(public.resolve())] if public else []
    subprocess.run([MOTION / "node_modules/.bin/remotion", "render", name, target.resolve(),
                    *extra, "--props=" + json.dumps(props, ensure_ascii=False), "--concurrency=2",
                    "--is-production=false", "--log=error"], cwd=MOTION, check=True)


def selected_stills(selection, video):
    rows = json.loads(selection.read_text(encoding="utf-8"))
    require(isinstance(rows, dict) and isinstance(rows.get("shots"), list), "需要 selection.json")
    images = {}
    for row in rows["shots"]:
        require(isinstance(row, dict) and re.fullmatch("U[0-9]+", str(row.get("utterance"))), "选镜编号无效")
        key = row["utterance"]
        pick = row.get("chosen")
        require(isinstance(pick, dict) and pick.get("kind") == "image" and key not in images
                and isinstance(pick.get("path"), str), f"{key} 需要唯一的入选静图")
        path = Path(pick["path"])
        require(path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg"), f"缺少图片 {path}")
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest()[:16] == pick.get("id"),
                    f"{key} 图片已更改，请重新选镜")
        images[key] = path
    require(set(images) == {clip.get("id") for clip in video}, "选镜编号与 V1 不一致")
    return images


def run(plan, base, check=False, composition=None, selection=None):
    paths, tracks, cues = validate(plan, base, composition)
    require(not selection or composition, "--selection 需配合 --composition")
    images = selected_stills(selection, tracks["V1"]) if selection else {}
    frames = plan["output"]["frames"]
    if check:
        print(f"清单与文件路径有效，共 {frames} 帧，轨道 {sorted(tracks)}，字幕 {len(cues)} 条")
        return
    if composition:
        folder = OUTPUT / ("motion_" + uuid4().hex[:8])
        folder.mkdir(parents=True, exist_ok=False)
        paths["motion"] = folder / (composition + ".mp4")
        print(folder, flush=True)
        props = {"theme": plan.get("theme", ""), "video": tracks["V1"], "frames": frames}
        public = base / "assets"
        if images:
            public = shutil.copytree(public, folder / "assets", ignore=shutil.ignore_patterns("*.wav"))
            props["stills"] = {}
            for key, path in images.items():
                name = key + path.suffix.lower()
                shutil.copyfile(path, public / name)
                props["stills"][key] = name
            shutil.copyfile(selection, folder / "selection.json")
        render_motion(composition, paths["motion"], props, public)
        resolved = {**plan, "assets": {k: str(v) for k, v in paths.items()}}
        (folder / "edit.json").write_text(json.dumps(resolved, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.path.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
    import DaVinciResolveScript
    resolve = DaVinciResolveScript.scriptapp("Resolve")
    require(resolve, "未连接到 Resolve Studio，请检查应用是否运行、Local 权限与宿主执行环境")
    manager = resolve.GetProjectManager()
    project = pilot_project(manager)
    uid = project.GetUniqueId()
    timeline, items, directory = assemble(project, paths, tracks, frames, cues)
    require(manager.GetCurrentProject().GetUniqueId() == uid and
            project.GetCurrentTimeline().GetUniqueId() == timeline.GetUniqueId()
            and manager.SaveProject(), "工程或时间线已切换，或保存失败")
    job, status = render(project, directory, any(k.startswith("A") for k in tracks), bool(cues))
    report = {"version": resolve.GetVersionString(), "project": project.GetName(), "project_id": uid,
              "timeline": timeline.GetName(), "timeline_id": timeline.GetUniqueId(),
              "start_timecode": START_TC, "fps": 24, "frames": frames, "clips": items,
              "subtitles": cues, "render_job": job, "status": status}
    (directory / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(directory / "preview.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--check", action="store_true", help="仅检查清单结构和文件路径")
    parser.add_argument("--composition", help="先按时间线渲染指定 Remotion 合成，生成 motion 素材")
    parser.add_argument("--selection", type=Path, help="通过 V1 的 id 引用选镜表中已核对的静图")
    args = parser.parse_args()
    try:
        run(json.loads(args.plan.read_text(encoding="utf-8")), args.plan.resolve().parent,
            args.check, args.composition, args.selection)
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

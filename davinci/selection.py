"""Match a storyboard to local Vision samples without changing source media."""
import hashlib
import json
import os
import re
from pathlib import Path

from edit import require

# Framing guidance for generated stills. Source footage keeps its original camera work.
STYLES = {
    "travel": ("大远景交代地点", "中景沿行进方向展开", "近景突出当地细节"),
    "event": ("全景交代现场", "近景抓住动作峰值", "反打捕捉观众反应"),
    "product": ("正面展示完整轮廓", "微距突出材质", "中景展示使用环境"),
    "documentary": ("环境与人物同框", "平视观察人物", "手部或物件特写"),
}

# Briefs can supply more specific Vision identifiers with [visual:tag,tag].
LABELS = {
    "小巷|街巷|巷子": "alley", "菜摊|青菜|蔬菜": "vegetable", "馄饨": "wonton",
    "鸡头米|芡实": "fox_nut", "菜篮": "basket_container", "店面": "storefront",
    "木屋": "house_single roof door", "树林|森林|松林": "forest evergreen tree", "山雾|薄雾": "haze",
    "山峰|高山": "mountain", "公路": "road", "列车|火车": "train train_real", "车站": "train_station",
    "沙滩|海滩": "beach", "大海|海面": "ocean", "日出|日落|朝阳": "sunset_sunrise",
    "月光|月亮": "moon", "灯塔": "lighthouse", "湖": "lake", "帆船": "sailboat",
    "街道|街头": "street", "城市": "cityscape", "露营": "camping", "雪地": "snow",
    "咖啡豆": "coffee_bean", "咖啡(?!豆)": "coffee", "窗边|窗台": "window", "杯": "cup mug",
    "面包": "bread", "美食": "food", "演唱会|音乐会": "concert", "人群": "crowd", "烟花": "fireworks",
    "吉他": "guitar", "话筒|麦克风": "microphone", "手机": "phone", "相机": "camera",
    "笔记本电脑": "laptop", "键盘": "computer_keyboard", "耳机": "headphones", "单车|自行车": "bicycle",
}


def query(shot):
    if "tags" in shot:
        return shot["tags"]
    return sorted({tag for pattern, tags in LABELS.items() if re.search(pattern, shot["text"])
                   for tag in tags.split()})


def load_assets(path):
    if not path:
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    assets = data.get("assets") if isinstance(data, dict) else None
    require(isinstance(assets, list), "素材索引缺少 assets")
    for item in assets:
        require(isinstance(item, dict) and item.get("kind") in ("image", "video")
                and isinstance(item.get("path"), str) and Path(item["path"]).is_absolute()
                and isinstance(item.get("sha256"), str) and re.fullmatch("[0-9a-f]{64}", item["sha256"])
                and item.get("id") == item["sha256"][:16], "素材索引格式错误")
        count = item.get("frames") if item["kind"] == "video" else 1
        samples = item.get("samples")
        require(type(count) is int and count > 0 and isinstance(samples, list)
                and len(samples) == (count + 11) // 12,
                f"抽帧索引不完整 {item['path']}")
        for i, sample in enumerate(samples):
            require(isinstance(sample, dict) and sample.get("frame", 0) == 12 * i
                    and isinstance(sample.get("thumbnail"), str)
                    and re.fullmatch(r"[a-zA-Z0-9_-]+\.jpg", sample["thumbnail"])
                    and type(sample.get("contrast")) is int and isinstance(sample.get("labels"), dict)
                    and all(type(v) in (float, int) and 0 <= v <= 1 for v in sample["labels"].values()),
                    "视觉标签或对比度无效")
        # A reviewed still can replace machine labels. Never extend a still correction to a video.
        review = Path(item["path"] + ".tags.json")
        if item["kind"] == "image" and review.is_file():
            override = json.loads(review.read_text(encoding="utf-8"))
            require(isinstance(override, dict) and override.get("sha256") == item["sha256"],
                    f"复核标签对应的素材已变更 {review}")
            tags = override.get("tags")
            require(isinstance(tags, list) and all(isinstance(t, str) and re.fullmatch("[a-z0-9_]+", t)
                                                  for t in tags), f"复核标签无效 {review}")
            samples[0]["labels"] = dict.fromkeys(tags, 1)
            item["review"] = str(review)
    return assets


def candidates(asset, tags, length):
    samples = asset["samples"]
    video = asset["kind"] == "video"
    if video and asset["frames"] < length:
        return
    width = (length + 11) // 12 if video else 1
    for i, sample in enumerate(samples):
        start = sample.get("frame", 0)
        if video and start + length > asset["frames"]:
            break
        window = samples[i:i+width]
        if any(s["contrast"] < 16 or not tags.intersection(s["labels"]) for s in window):
            continue
        hits = {t: round(sum(s["labels"].get(t, 0) for s in window) / width, 3) for t in sorted(tags)}
        hits = {k: v for k, v in hits.items() if v >= 0.08}
        if not hits:
            continue
        yield {"id": asset["id"], "path": asset["path"], "kind": asset["kind"], "in": start,
               "out": start + length, "matches": hits, "score": round(sum(hits.values()), 3),
               "thumbnail": window[width//2]["thumbnail"]}


def select(shots, library):
    assets = load_assets(library)
    verified = set()
    used = []
    requests = []
    for shot in shots:
        if "style" in shot:
            shot["framing"] = STYLES[shot["style"]][shot["index"] % 3]
        tags = query(shot)
        ranked = []
        if tags and shot["scene"] != "real" and "source" not in shot and "image" not in shot:
            for asset in assets:
                ranked.extend(candidates(asset, set(tags), shot["frames"]))
        ranked.sort(key=lambda c: -c["score"])
        requests.append((shot, tags, ranked))

    # Allocate scarce subjects first. Reuse a long source only at disjoint times.
    report = []
    for shot, tags, ranked in sorted(requests, key=lambda r: len({c["id"] for c in r[2]})):
        pick = next((c for c in ranked if not any(
            c["id"] == u["id"] and (c["kind"] == "image" or
                                    c["in"] < u["out"] and u["in"] < c["out"]) for u in used)), None)
        row = {"utterance": shot["utterance"], "text": shot["text"], "frames": shot["frames"],
               "tags": tags, "chosen": pick, "top": ranked[:3]}
        if "source" in shot or "image" in shot:
            row["locked"] = shot.get("source") or shot["image"]
        elif pick:
            path = Path(pick["path"])
            asset = next(a for a in assets if a["id"] == pick["id"])
            if path not in verified:
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                require(digest == asset.get("working_sha256", asset["sha256"]),
                        f"素材已变化，请重新建立索引 {path}")
                verified.add(path)
            if "original" in asset:
                row["original"] = asset["original"]
            if "review" in asset:
                row["review"] = asset["review"]
            used.append(pick)
            if pick["kind"] == "image":
                shot["image"] = str(path)
            else:
                shot.update(source=str(path), source_start=pick["in"])
        elif shot["scene"] in ("visual", "real"):
            real = shot["scene"] == "real"
            name = f"shot-{shot['index']+1:02}" + (".mp4" if real else ".png")
            row["needed"] = name
            if not real:
                intent = shot.get("framing", "单一画面")
                row["prompt"] = (f"《{shot['title']}》竖屏 9:16，{intent}。表现{shot['text'].replace('|', '')}"
                                 "主体居中，和相邻镜头保持光线与色调一致，底部留字幕空间，无文字或标志。")
            shot["missing"] = name
        else:
            row["template"] = shot["scene"]
        report.append(row)
    return sorted(report, key=lambda r: int(r["utterance"][1:]))


def write_review(folder, library, decisions):
    review = {"library": str(library.resolve()) if library else None, "shots": decisions}
    (folder / "selection.json").write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 选镜复核", "", "时间单位为 24 fps 工作副本帧，出点不包含在内。", ""]
    for row in decisions:
        lines += [f"## {row['utterance']} · {row['frames']} 帧", "", "    " + row["text"], ""]
        if row["chosen"]:
            pick = row["chosen"]
            thumb = os.path.relpath(library.parent / pick["thumbnail"], folder)
            source = f"第 {pick['in']} 至 {pick['out']} 帧" if pick["kind"] == "video" else "整幅"
            origin = "已复核" if "review" in row else "Vision"
            lines += [f"![入选画面](<{thumb}>)", "", f"{source} · {origin} · " + " / ".join(pick["matches"]),
                      "", "    " + pick["path"]]
        elif "needed" in row:
            lines += [f"待补 {row['needed']}", "", "    " + row.get("prompt", "需要已核实的真实镜头")]
        elif "locked" in row:
            lines += ["已指定素材", "", "    " + row["locked"]]
        else:
            lines.append("动画模板 " + row["template"])
        lines.append("")
    (folder / "selection.md").write_text("\n".join(lines), encoding="utf-8")

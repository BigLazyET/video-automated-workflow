# 谁叫醒了这条街？

24 秒竖屏短片，以苏州葑门横街早市为背景。片子以手绘关键画、分层动画和拟音重现日常生活。没有现场影像或采访。生成图和调好电平的声音保存在 [assets](assets/)，无需重新向模型请求素材。

[导演分镜](production/script.md) · [实地资料依据](production/research.md) · [素材和工具](production/paths.md) · [生成提示词](production/prompts.md) · [时间线](market.json) · [质检与迭代](production/quality.md)

## 在这台 Mac 复现

使用仓库根目录，按 [Resolve 运行环境](../../README.md) 准备 Remotion、宿主 Python 和 Resolve Studio。第一组命令只读取素材、生成选镜表。第二组才会在独立时间线中渲染成片。可给第一行追加 `davinci/examples/coffee/assets` 重做跨题材测试。

```sh
INDEX=$(swift davinci/index.swift davinci/examples/fengmen/assets)
PLAN=$(python3 -X utf8 davinci/story.py davinci/examples/fengmen/brief.txt --library "$INDEX" --plan-only | head -n 1)
SELECTION="$(dirname "$PLAN")/production/selection.json"
cat "$(dirname "$PLAN")/production/selection.md"
```

选镜表中应依次为清晨的街巷、青菜、鸡头米、馄饨、提篮的街坊、热闹的街巷。确认构图及动作后继续。鸡头米图片的复核标签保存在同目录，换图后要重新核对。

```sh
python3 -X utf8 davinci/edit.py davinci/examples/fengmen/market.json --composition Fengmen --selection "$SELECTION" --check
python3 -X utf8 davinci/edit.py davinci/examples/fengmen/market.json --composition Fengmen --selection "$SELECTION"
```

`brief.txt` 仅用来找画面，第一步生成的默认字数时长不用于剪辑。导演版时长取自 `market.json`。同一个选镜号 U03 分出手部和碗口两镜。动作位置以 [Fengmen.tsx](../../motion/src/Fengmen.tsx) 为准。画面先合成再交给 Resolve，声音用独立 WAV。合成成功后，若只想修改混音，可修改本次 `motion_*/edit.json` 的副本再调用 `edit.py`，无需再次渲染动画。时间线可单独替换原片。

## 交付处理

在命令行将 `FFMPEG` 设为本机完整 FFmpeg 可执行文件路径，`PREVIEW` 设为 Resolve 输出的 preview.mp4。此处 24 秒和 3 dB 仅适用于本次混音。只复制画面，音频收至最后一帧并调整整体响度，保留原始预览。

```sh
"$FFMPEG" -n -i "$PREVIEW" -map 0:v:0 -map 0:a:0 -c:v copy -af "atrim=duration=24,volume=3dB" -c:a aac -b:a 256k -movflags +faststart -metadata title="谁叫醒了这条街？" -metadata comment="苏州葑门横街 · AI 艺术重现" "谁叫醒了这条街.mp4"
"$FFMPEG" -hide_banner -nostats -i "谁叫醒了这条街.mp4" -vf blackdetect=d=0.1,freezedetect=n=-50dB:d=0.75 -af ebur128=peak=true -f null -
```

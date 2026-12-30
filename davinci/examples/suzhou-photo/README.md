# 谁叫醒了这条街？ · 苏州街市摄影版

[观看 24 秒竖屏成片](../../output/fengmen-photo/谁叫醒了这条街-实景版.mp4) · [摄影师、原页、地点和使用范围](production/paths.md) · [分镜及音轨](market.json) · [构图与文字](../../motion/src/PhotoEssay.tsx)

从山塘街的泊船切到行船，先听到车铃，再看到树下骑车的人。开门声接常熟街边小店。接下来两组近景和远景反着剪，先从斗笠看到满车水果，再从糕盘上的手退到围在车边的顾客。字幕里的“早”既指赶早，也是问候。

## 选镜与复现

只给本片索引核实过的实景照片。Vision 在卖糕摊主身上识别到了夹克和窗户，也容易混淆两张店面。两份 `*.tags.json` 以原文件指纹绑定人工核对的标记。换片时重新核验、建索引并复查构图。分镜文本只用于检索，时长由多轨清单决定。

在仓库根目录按 [Resolve 运行环境](../../README.md) 准备本机工具，先复核选镜，再渲染新时间线。

```sh
INDEX=$(swift davinci/index.swift davinci/examples/suzhou-photo/assets)
PLAN=$(python3 -X utf8 davinci/story.py davinci/examples/suzhou-photo/brief.txt --library "$INDEX" --plan-only | head -n 1)
SELECTION="$(dirname "$PLAN")/production/selection.json"
cat "$(dirname "$PLAN")/production/selection.md"
```

核对七张照片与来源表一致。U05 和 U07 各用两个景别。这里沿用静图选镜入口，需传选镜表，缺任一编号会在渲染前停止。脚本本身不能查证拍摄地点。

```sh
python3 -X utf8 davinci/edit.py davinci/examples/suzhou-photo/market.json --composition PhotoEssay --selection "$SELECTION" --check
python3 -X utf8 davinci/edit.py davinci/examples/suzhou-photo/market.json --composition PhotoEssay --selection "$SELECTION"
```

在 Resolve 中可重剪 9 段画面、调整 3 轨环境声。字和运镜已合入画面，修改时重渲染 PhotoEssay。仅预览画面时，在 davinci/motion 中执行 `pnpm run dev --public-dir=../examples/suzhou-photo/assets`，选择 PhotoEssay。

## 本机交付记录

- [选镜表](../../output/story_839c7ba8/production/selection.md)与[剪辑快照](../../output/motion_dc24943c/edit.json)。工程 Codex_Pilot_cbcae8c0。保留手绘版及初剪 Pilot_cc257b3c。二剪 [Pilot_4c404911](../../output/Codex_Pilot_cbcae8c0/Pilot_4c404911/report.json) 单独标注两处地点，糕盘特写收紧，末镜往左移保留顾客。左侧边缘人物仍只露出一部分。
- 逐镜抽查，核对源图指纹、片段回读和全部切点，完整回听。交付用 FFmpeg 复制视频流，音频按 `atrim=duration=24,volume=5dB` 处理，AAC 256 kb/s。增益只用于该混音。
- 成片 H.264、1080×1920、24 fps、576 帧、48 kHz 双声道。综合响度 −20.1 LUFS，真峰值 −2.4 dBTP。未检测到 ≥0.1 秒黑场或 ≥0.75 秒冻结。Python 19 项测试、ESLint 和 TypeScript 通过。

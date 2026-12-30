# 工具与素材记录

本次按用户授权由 Codex 自主选风格、审看初剪和迭代，未要求用户逐轮确认。采用 SkillsPocket 的 remotion-personal-video 中的准备、脚本、时间线、素材、音效和质检方法。采用本项目已有的官方 Remotion 4.0.551、remotion-markup、remotion-interactivity 和 remotion-render 做合成、排版、画面与时间控制。胶片式街市动画无需另装产品宣传或讲解型社区模板。未安装第三方生成服务。

七张图来自内置 ImageGen，提示词和参考关系见 [prompts.md](prompts.md)。U01–U06 对应 lane、greens、peel、bowl、greet、bustle。cycle 是独立透明前景。用本机宋体排版，没有分发字体。来源为项目生成素材，未混入网页媒体。未作商业授权审计。

| 素材 | 来源和去向 | 技术处理 |
| --- | --- | --- |
| market.wav | Sound 菜场人声与脚步，A1 | 24 秒，+25 dB，开场 0.25 秒淡入，末尾 1.2 秒淡出 |
| stall.wav | Sound 卷帘、洒水、拆壳和落米，A2 分切四段 | 12 秒，洒水部分增益 3 倍，末段 1.6 倍 |
| birds.wav | 复用项目中 Sound 的鸟鸣，A3 | 取 3.75 秒，−4 dB，末段淡出 |
| bell.wav | Sound 汤水、碗勺、篮子和车铃，A3 分切三段 | 10 秒，−1 dB，末段淡出 |

源区间和落帧见 [market.json](../market.json)。全片无新增合成声音库条目。没有配乐，没有现场采录。导出混音分段重叠试听通过。原始 Sound 续作数据未纳入示例。

本机最终选镜表在 davinci/output/story_fc5c0715/production/selection.json，合成、执行清单和选镜快照在 davinci/output/motion_ddbe3a42。Resolve 工程 Codex_Pilot_cbcae8c0，时间线 Pilot_53ab37a0。重跑会创建新的目录和时间线，勿移走旧时间线引用的文件。

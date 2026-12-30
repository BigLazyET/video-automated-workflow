# 山里第一杯 · 无原片选镜测试

[分镜稿](brief.txt)按木屋、磨豆、窗边的顺序讲故事。画面为虚构示意。内置 ImageGen 分别生成三张图片，保存到本目录的 `assets/`。刻意使用与镜头顺序无关的名称，脚本只从像素提取标签。三个镜头各 66 帧，共 198 帧，24 fps。图像采用 Remotion 的推近、横移和拉远，物体本身没有生成连续动作。

| 成片区间 | 入选素材 | 本次识别证据 |
| --- | --- | --- |
| 0–2.75 秒 | [木屋](assets/DSC_0317.png) | door、haze、roof |
| 2.75–5.50 秒 | [磨豆机](assets/DSC_0403.png) | coffee_bean |
| 5.50–8.25 秒 | [窗边](assets/DSC_0295.png) | cup、mug、window |

同批索引还包含两段已有试片。月亮与日出未入选。系统标签会随系统版本变化，重跑时应先看 `production/selection.md`。人声和配乐均无。Sound 单独生成鸟鸣、研磨和放杯声，整体增益 +11 dB，开场淡入 0.15 秒，收尾淡出 0.6 秒。导出混音实测 −27.7 LUFS，真峰值 −4.2 dBTP。此值仅针对本次环境音预览。

## ImageGen 提示词

### DSC_0317.png

Vertical 9:16 full bleed cinematic outdoor editorial photograph, no words. A beautiful lone tiny wood A-frame coffee cabin nestled among tall pine trees in the misty mountains at dawn, viewed from the winding dark gravel trail leading straight to the golden open door. Center the warmly illuminated cabin in the middle third. Light rays through fog, luminous silver sage green layered mist high in the frame and darker foreground. Muted evergreen and amber color palette, atmospheric 35mm film quality, tactile and realistic, Japanese travel magazine. No people, no graphics, no signage, no collage. Keep the bottom fifth quiet and dark for later subtitles.

### DSC_0403.png

Vertical 9:16 full bleed macro cinematic editorial photograph. A very close angled view into an open vintage hand-powered coffee grinder. Rich medium roasted brown coffee beans filling a worn golden brass circular hopper. Focus on the textures of beans and concentric golden rim in raking shafts of morning sun coming from upper left. Warm caramel glints on coffee beans. Textural wood grain of the coffee grinder's box base on the edge of frame, dark evergreen bokeh through a pinewood cabin window in background. Minimalist Japanese coffee roastery magazine editorial, tactile film grain. Strong diagonal composition with the copper rim framing beans. No typography, no logo, no people, no mug. Keep lower fifth dark and quiet for subtitles.

### DSC_0295.png

Vertical 9:16 full bleed cinematic photograph for a quiet Japanese coffee and travel magazine, final shot. An artisan straight-sided low warm cream speckled stoneware cup of black coffee in the center sitting on a thick rustic wooden sill, dark silhouetted wooden window frames at edges, towering pine trees and layers of luminous misty green mountains beyond in soft focus at dawn. Thin delicate steam visibly lit by a narrow shaft of golden light from the upper left. Deep pine green and amber palette, tactile realistic grain, 50mm lens, analog film. Relaxed asymmetric composition. No human, no writing or signage. Keep bottom fifth dark for subtitles.

## Sound 环境音提示词

Clean cinematic close-mic sound design for a tiny woodland cafe. Natural continuous quiet birdsong and soft leaves rustling in a misty morning forest in the distance throughout. Move into the cabin to hear a hand coffee grinder, then a cup is set down on wood. Warm intimate and realistic. No music, no people, no speech.

- 0–2.75 s · Very light woodland air with two sweet distinct chirps of a songbird.
- 2.75–5.5 s · Close-up dry rattle of a few coffee beans then rhythmic soft crunchy cranking of a manual coffee grinder for two turns. Birds distant.
- 5.5–8.3 s · Grinding stops. Single gentle ceramic cup placement against a wood sill. Birds and air return clearly and taper away.

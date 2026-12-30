# Remotion 单镜头模板

使用 Node 24 和 pnpm 11。在本目录准备渲染所需的依赖和配套浏览器。

```sh
pnpm install --frozen-lockfile --ignore-scripts
pnpm exec remotion browser ensure
pnpm lint
pnpm exec remotion studio --no-open
```

Studio 默认预览《海上来信》的月夜镜头。每次渲染由 [story.py](../story.py) 传入片名、场景、镜头序号和帧数。[Composition.tsx](src/Composition.tsx) 生成 SVG 动画，或从本次渲染的 images 目录载入照片并按帧运镜。照片和运镜由分镜参数控制，需要调整时改源码或换图重渲染。剪辑、音频与字幕在 Resolve 中合成。

本机使用 Webpack，避免加载 macOS 拒绝的 Rspack 原生模块。当前脚本按试剪预览模式渲染。正式投产前请按使用场景核对 [Remotion 许可](https://www.remotion.dev/license)及渲染参数。

import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  random,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import {
  createContext,
  useContext,
  type CSSProperties,
  type ReactNode,
} from "react";
const Selected = createContext<string | undefined>(undefined);

const paper = "#fff4d8";
const ink = "#123c44";
const seal = "#bc3920";
const serif = '"Songti SC", "STSong", serif';
const ease = (frame: number, start: number, end: number) =>
  interpolate(frame, [start, end], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 0.62, 0.34, 1),
  });

const Lettering = ({
  children,
  at = 0,
  size = 86,
  style,
}: {
  children: string;
  at?: number;
  size?: number;
  style?: CSSProperties;
}) => {
  const f = useCurrentFrame();
  return (
    <div
      style={{
        position: "absolute",
        whiteSpace: "nowrap",
        fontFamily: serif,
        fontSize: size,
        fontWeight: 900,
        lineHeight: 1.15,
        letterSpacing: 4,
        color: paper,
        textShadow: "0 3px 20px #06182666",
        ...style,
      }}
    >
      {Array.from(children, (glyph, i) => {
        const t = ease(f, at + i * 2, at + i * 2 + 10);
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              opacity: t,
              transform: `translateY(${(1 - t) * size * 0.38}px)`,
            }}
          >
            {glyph}
          </span>
        );
      })}
    </div>
  );
};

const Stamp = ({
  children,
  at = 0,
  style,
}: {
  children: string;
  at?: number;
  style?: CSSProperties;
}) => {
  const t = ease(useCurrentFrame(), at, at + 7);
  return (
    <div
      style={{
        position: "absolute",
        opacity: t,
        transform: `scale(${1.4 - t * 0.4}) rotate(-3deg)`,
        font: "700 39px " + serif,
        letterSpacing: 4,
        background: seal,
        padding: "9px 16px",
        color: paper,
        boxShadow: "inset 0 0 0 3px #ffd69f88",
        ...style,
      }}
    >
      {children}
    </div>
  );
};

const Plate = ({
  name,
  transform,
  children,
}: {
  name: string;
  transform: string;
  children?: ReactNode;
}) => (
  <AbsoluteFill style={{ transform }}>
    <Img
      src={staticFile(useContext(Selected) ?? name + ".png")}
      style={{ height: "100%", width: "100%", objectFit: "cover" }}
    />
    {children}
  </AbsoluteFill>
);

const Morning = ({ title }: { title: string }) => {
  const f = useCurrentFrame();
  const open = ease(f, 4, 23);
  return (
    <>
      <Plate name="lane" transform={`scale(${1 + f * 0.0011})`}>
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 26% 52%,#ffa21f66,transparent 15%)`,
            mixBlendMode: "screen",
            opacity: 0.78 + 0.19 * Math.sin(f * 0.22),
          }}
        />
      </Plate>
      <AbsoluteFill
        style={{
          height: "104%",
          transform: `translateY(${-102 * open}%)`,
          background:
            "linear-gradient(110deg,#061720a8,transparent,#091d26a6), repeating-linear-gradient(#304d52 0px, #203b42 62px, #38555a 65px,#132b34 70px,#10252c 76px)",
          borderBottom: "36px solid #142b2e",
          boxShadow: "0 35px 70px #070d18aa",
        }}
      >
        <div
          style={{
            position: "absolute",
            bottom: 132,
            left: 462,
            width: 156,
            height: 42,
            border: "15px solid #0a171e",
            borderTop: "none",
            borderRadius: 18,
          }}
        />
      </AbsoluteFill>
      <AbsoluteFill
        style={{ opacity: 1 - ease(f, 86, 96), textAlign: "center" }}
      >
        <Stamp at={22} style={{ alignSelf: "center", top: 140 }}>
          苏州 · 葑门横街
        </Stamp>
        <Lettering at={26} size={146} style={{ top: 250, width: "100%" }}>
          {title.slice(0, 4)}
        </Lettering>
        <Lettering
          at={34}
          size={164}
          style={{ top: 424, width: "100%", paddingLeft: 70 }}
        >
          {title.slice(4)}
        </Lettering>
        <Lettering
          at={30}
          size={34}
          style={{ bottom: 142, width: "100%", letterSpacing: 7 }}
        >
          AI 艺术重现
        </Lettering>
      </AbsoluteFill>
    </>
  );
};

const Greens = () => {
  const f = useCurrentFrame();
  return (
    <>
      <Plate
        name="greens"
        transform={`translate(${-64 + f * 1.65}px,${40 - f}px) scale(1.16)`}
      />
      <svg viewBox="0 0 1080 1920" style={{ position: "absolute" }}>
        {Array.from({ length: 156 }, (_, i) => {
          const t = f - 4 - random(i) * 24;
          const duration = 12 + random(i + 200) * 12;
          if (t < 0 || t > duration + 6) return null;
          const x =
            1300 + random(i + 400) * 620 - t * (26 + random(i + 600) * 60);
          const y = 170 + random(i + 800) * 440 - 19 * t + 2.7 * t * t;
          const r = 2 + random(i + 1200) * 7;
          return (
            <ellipse
              key={i}
              cx={x}
              cy={y}
              rx={r}
              ry={r * (1.15 + t * 0.04)}
              fill="#fff7cd"
              opacity={0.88 * (1 - ease(t, duration - 4, duration + 6))}
              transform={`rotate(${86 - t * 2.7} ${x} ${y})`}
            />
          );
        })}
        {[
          [300, 970],
          [590, 760],
          [250, 565],
          [720, 1010],
        ].map(([x, y], i) => {
          const t = ease(f, 22 + i * 8, 38 + i * 8);
          return (
            <path
              key={i}
              fill={paper}
              d="M0 -55 Q3 -3 32 0 Q3 2 0 55 Q-3 2 -32 0 Q-3 -3 0 -55"
              transform={`translate(${x} ${y}) scale(${Math.sin(t * Math.PI)})`}
            />
          );
        })}
      </svg>
      <Lettering size={82} at={4} style={{ top: 160, left: 86 }}>
        先给青菜
      </Lettering>
      <Lettering size={112} at={16} style={{ top: 263, left: 86 }}>
        洗把脸。
      </Lettering>
    </>
  );
};

const Shell = () => {
  const f = useCurrentFrame();
  const scale =
    1.05 + f * 0.004 + 0.18 * ease(f, 10, 14) + 0.15 * ease(f, 25, 30);
  return (
    <>
      <Plate name="peel" transform={`scale(${scale})`} />
      <AbsoluteFill
        style={{
          background: "linear-gradient(180deg,#071d2c99,transparent 34%)",
        }}
      />
      <Stamp at={2} style={{ top: 175, left: 90 }}>
        葑门时鲜
      </Stamp>
      <Lettering at={8} size={108} style={{ top: 265, left: 85 }}>
        手剥鸡头米
      </Lettering>
      {[11, 26].map((at) => {
        const t = ease(f, at, at + 11);
        return (
          <svg
            key={at}
            viewBox="0 0 1080 1920"
            style={{ position: "absolute", opacity: 1 - t }}
          >
            {f >= at &&
              [-40, -12, 16, 45].map((a) => (
                <path
                  key={a}
                  d="M0 0 L6 -117 L-7 -94Z"
                  fill="#ffef9d"
                  transform={`translate(${540 - 124 * scale} ${960 - 85 * scale}) rotate(${a - 30}) translate(0 ${-35 - t * 86})`}
                />
              ))}
          </svg>
        );
      })}
    </>
  );
};

const Pearls = () => {
  const f = useCurrentFrame();
  return (
    <>
      <Plate
        name="peel"
        transform={`scale(${2.28 + f * 0.002}) translate(-24%,-27%)`}
      />
      <svg viewBox="0 0 1080 1920" style={{ position: "absolute" }}>
        <defs>
          <radialGradient id="pearl" cx="30%" cy="24%" r="80%">
            <stop stopColor="#fffbea" />
            <stop offset=".45" stopColor="#ffe6bf" />
            <stop offset="1" stopColor="#c29666" />
          </radialGradient>
        </defs>
        {[15, 22].map((at, i) => {
          const t = f - at;
          const x = i ? 556 - Math.min(t, 14) * 3 : 280 + Math.min(t, 14) * 4;
          const y =
            1394 -
            i * 174 +
            (t < 0 ? -5.7 * t * t : t < 9 ? 4 * t * (t - 9) : 0);
          return (
            <g key={at} transform={`translate(${x} ${y})`}>
              <ellipse
                rx="91"
                ry="55"
                cy="57"
                fill="#72301a"
                opacity={0.24 * ease(t, -3, 1)}
              />
              <circle r="94" fill="url(#pearl)" />
              <ellipse
                cx="-34"
                cy="-44"
                rx="18"
                ry="10"
                transform="rotate(-20)"
                fill="#fffef3"
              />
              <ellipse
                rx={90 + ease(t, 0, 10) * 124}
                ry={64 + ease(t, 0, 10) * 56}
                stroke={paper}
                strokeWidth="7"
                fill="none"
                opacity={t < 0 ? 0 : 1 - ease(t, 0, 10)}
              />
            </g>
          );
        })}
      </svg>
      <Lettering at={15} size={138} style={{ top: 270, left: 110 }}>
        叮
      </Lettering>
      <Lettering at={22} size={107} style={{ top: 405, left: 286 }}>
        叮
      </Lettering>
    </>
  );
};

const Breakfast = () => {
  const f = useCurrentFrame();
  return (
    <>
      <Plate
        name="bowl"
        transform={`scale(${1.26 - 0.16 * ease(f, 0, 66) - 0.00085 * f})`}
      >
        <svg viewBox="0 0 1080 1920" style={{ position: "absolute" }}>
          {Array.from({ length: 8 }, (_, i) => {
            const drift = Math.sin(f * 0.07 + i * 3) * 83;
            const x = 258 + i * 77;
            const y = 860 + 85 * Math.cos(i * 2);
            return (
              <path
                key={i}
                d={`M${x} ${y} c${drift} -200 ${-drift * 2} -271 ${drift} -424 s${-drift} -277 -40 -435`}
                strokeWidth={65 + i * 4}
                stroke="#fff9cd"
                fill="none"
                strokeLinecap="round"
                strokeDasharray="230 560"
                strokeDashoffset={f * (4 + i * 0.5) + 189 * i}
                style={{ filter: "blur(29px)" }}
                opacity={0.13 + 0.06 * Math.sin(i + f * 0.08)}
              />
            );
          })}
          {[10, 22, 32, 83, 86].map((at, i) => {
            const t = ease(f, at, at + 19);
            return (
              f >= at && (
                <ellipse
                  key={at}
                  cx={i < 3 ? 478 : 698}
                  cy={i < 3 ? 960 : 885}
                  rx={20 + 212 * t}
                  ry={10 + 88 * t}
                  stroke="#fffaab"
                  strokeWidth="5"
                  fill="none"
                  opacity={0.84 * (1 - t)}
                />
              )
            );
          })}
          {Array.from({ length: 18 }, (_, i) => {
            const t = f - 4 - random(i) * 24;
            const x = 330 + random(i + 400) * 400;
            const y = 884 + random(i + 700) * 287;
            return (
              t >= 0 && (
                <ellipse
                  key={i}
                  cx={x - Math.min(0, t - 13) * 7}
                  cy={y - 6 * Math.min(0, t - 13) ** 2 + 5 * Math.sin(t * 0.25)}
                  rx="18"
                  ry={9 + 4 * Math.sin(t * 0.4)}
                  stroke="#4c6813"
                  strokeWidth="7"
                  fill="none"
                  transform={`rotate(${((i % 3) - 1) * 21} ${x} ${y})`}
                />
              )
            );
          })}
        </svg>
      </Plate>
      <Stamp at={8} style={{ top: 183, right: 97 }}>
        街口早饭
      </Stamp>
      <Lettering at={13} size={111} style={{ right: 90, top: 275 }}>
        泡泡馄饨
      </Lettering>
    </>
  );
};

const Neighbours = () => {
  const f = useCurrentFrame();
  const rise = ease(f, 0, 70);
  return (
    <>
      <Plate
        name="greet"
        transform={`translateY(${-65 + rise * 170}px) scale(${1.14 + rise * 0.14})`}
      />
      <AbsoluteFill
        style={{ background: "linear-gradient(transparent 62%,#091718a3)" }}
      />
      <Lettering
        at={27}
        size={142}
        style={{ top: 1360, left: 129, transform: "rotate(-6deg)" }}
      >
        早啊！
      </Lettering>
    </>
  );
};

const Street = () => {
  const f = useCurrentFrame();
  return (
    <>
      <Plate
        name="bustle"
        transform={`scale(${1.21 - 0.205 * ease(f, 0, 120)})`}
      />
      <Lettering
        at={27}
        size={90}
        style={{ color: ink, top: 165, left: 363, textShadow: "none" }}
      >
        街坊们
      </Lettering>
      <Lettering
        at={40}
        size={89}
        style={{ color: ink, top: 289, left: 320, textShadow: "none" }}
      >
        叫醒了彼此。
      </Lettering>
      <Stamp at={63} style={{ top: 433, left: 453 }}>
        葑门横街
      </Stamp>
    </>
  );
};

const Passing = () => {
  const f = useCurrentFrame();
  const x = (f - 18) * 117;
  return (
    <Img
      src={staticFile("cycle.png")}
      style={{
        position: "absolute",
        width: 2775,
        left: x - 848,
        top: 32 + 5 * Math.sin(f),
        filter: "brightness(.65) blur(4px)",
      }}
    />
  );
};

type Frames = {
  frames: number;
  theme: string;
  stills?: Record<string, string>;
  video: { id: string; at: number; in: number; out: number; purpose: string }[];
};

export const Fengmen = ({ video, theme, stills }: Frames) => {
  const f = useCurrentFrame();
  if (video.length !== 7) throw new Error("葑门横街分镜需要七段 V1");
  const scenes = [
    <Morning key="s" title={theme} />,
    <Greens key="g" />,
    <Shell key="p" />,
    <Pearls key="k" />,
    <Breakfast key="b" />,
    <Neighbours key="n" />,
    <Street key="e" />,
  ];
  const end = video[6].at + video[6].out - video[6].in;
  return (
    <AbsoluteFill style={{ backgroundColor: "#102b32" }}>
      {video.map((row, i) => (
        <Sequence
          key={row.at}
          from={row.at}
          durationInFrames={row.out - row.in}
          name={row.purpose}
        >
          <Selected.Provider value={stills?.[row.id]}>
            {scenes[i]}
          </Selected.Provider>
        </Sequence>
      ))}
      <Sequence name="车铃过街" from={video[6].at - 18} durationInFrames={36}>
        <Passing />
      </Sequence>
      <AbsoluteFill
        style={{
          background: "#0a2023",
          opacity: ease(f, end - 14, end) * 0.97,
        }}
      />
    </AbsoluteFill>
  );
};

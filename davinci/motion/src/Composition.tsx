import {
  AbsoluteFill,
  Img,
  Interactive,
  interpolate,
  random,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type ShotProps = {
  title: string;
  scene: "moon" | "beacon" | "boat" | "dawn" | "abstract" | "visual";
  index: number;
  frames: number;
  image?: string;
  style?: "travel" | "event" | "product" | "documentary";
};

const series = (count: number) => Array.from({ length: count }, (_, i) => i);

const PaperBoat = ({
  t,
  x,
  y,
  size,
}: {
  t: number;
  x: number;
  y: number;
  size: number;
}) => (
  <g
    transform={`translate(${x} ${y + 9 * Math.sin(t * 2.7)}) rotate(${3 * Math.cos(t * 2.7)}) scale(${size})`}
  >
    <path d="M-330 -125 L-16 -46 L320 -130 L205 0 L-210 0Z" fill="#ec9072" />
    <path d="M-200 -40 L-25 -248 L182 -51 L-40 -5Z" fill="#fff4d6" />
    <path d="M-25 -248 L182 -51 L-13 -2Z" fill="#ffc48e" />
    <path d="M-330 -125 L37 -16 L-210 0Z" fill="#ffdbad" />
    <path d="M320 -130 L205 0 L-210 0Z" fill="#fff7df" />
    <path d="M-210 0 L210 0 L190 5Z" fill="#cd6b57" />
  </g>
);

const Coast = ({ scene, index }: Pick<ShotProps, "scene" | "index">) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const progress = frame / durationInFrames;
  const day = scene === "dawn";
  const beacon = scene === "beacon";
  const boat = scene === "boat";
  const horizon = boat ? 740 : 1120;
  const glow = day ? "#fff6b8" : "#ffda99";
  const lightX = beacon ? 340 : boat ? 920 : 540;
  const sky = day
    ? ["#3c5888", "#eb8270", "#ffce8d"]
    : boat
      ? ["#212350", "#98628a", "#fd9d86"]
      : ["#081434", "#163a68", "#428aa5"];
  return (
    <svg viewBox="0 0 1080 1920" width="100%" height="100%">
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor={sky[0]} />
          <stop offset=".65" stopColor={sky[1]} />
          <stop offset="1" stopColor={sky[2]} />
        </linearGradient>
        <linearGradient id="water" x2="0" y2="1">
          <stop stopColor={day ? "#de846a" : boat ? "#925378" : "#286887"} />
          <stop offset=".52" stopColor={day ? "#314968" : "#113553"} />
          <stop offset="1" stopColor="#06102a" />
        </linearGradient>
        <radialGradient id="halo">
          <stop stopColor={glow} stopOpacity=".5" />
          <stop offset="1" stopColor={glow} stopOpacity="0" />
        </radialGradient>
        <linearGradient id="beam">
          <stop stopColor="#fff6bb" stopOpacity=".95" />
          <stop offset="1" stopColor="#ffe59e" stopOpacity=".05" />
        </linearGradient>
      </defs>
      <rect width="1080" height={horizon + 2} fill="url(#sky)" />
      {series(132).map((i) => (
        <circle
          key={i}
          cx={random(i) * 1080}
          cy={random(i + 210) * horizon}
          fill="#fffbe4"
          r={random(i + 400) * 2 + 0.6}
          opacity={(day ? 0.2 : 0.7) + 0.18 * Math.sin(t * 2 + i)}
        />
      ))}
      {scene === "abstract" ? (
        <g
          transform={`translate(540 698) rotate(${index * 58 + progress * 36})`}
        >
          {series(23).map((i) => (
            <ellipse
              key={i}
              rx={380 - i * 8}
              ry={260 - i * 8}
              fill="none"
              stroke="#ffda99"
              strokeWidth="3"
              transform={`rotate(${i * (6 + progress * 3)})`}
            />
          ))}
        </g>
      ) : (
        !beacon &&
        !boat && (
          <g
            transform={`translate(${lightX} ${day ? 1170 - 385 * progress : 783 - 45 * progress})`}
          >
            <circle r="510" fill="url(#halo)" />
            <circle r={day ? 237 : 174} fill={day ? "#fff0b0" : "#fff6d8"} />
            {!day && (
              <circle
                r="202"
                fill="none"
                stroke="#fdd895"
                strokeWidth="1.5"
                opacity=".6"
              />
            )}
          </g>
        )
      )}
      {series(9).map((i) => (
        <g
          key={i}
          transform={`translate(${random(150 + i) * 1500 - 350 + t * (5 + i * 2)} ${horizon * (0.38 + random(98 + i) * 0.56)})`}
        >
          <path
            d="M-195 0 Q-95 -4 -66 -10 Q-22 -35 19 -15 Q52 -21 71 -8 L200 0Z"
            fill={day ? "#ffe7c2" : "#b3edf4"}
            opacity={day ? 0.35 : 0.14}
          />
        </g>
      ))}
      <g transform={`translate(0 ${horizon})`}>
        <path
          d="M0 -162 L184 -88 L259 -104 L395 -48 L645 -5 L819 -78 L912 -60 L1080 -133 V10 H0Z"
          fill="#243857"
          opacity=".48"
        />
        <path
          d="M0 -94 L64 -80 L209 -21 L336 -15 L432 0 H0 M1080 -91 L890 -34 L704 -23 L582 0 H1080"
          fill="#182e4a"
        />
        <rect width="1080" height={1920 - horizon} fill="url(#water)" />
        {series(125).map((i) => {
          const y = (i / 125) ** 1.5 * 740;
          const x =
            lightX +
            (random(i + 260) - 0.5) * (day ? 560 : 360) * (1 - y / 1100) +
            22 * Math.cos(i + t * 2);
          return (
            <ellipse
              key={i}
              cx={x}
              cy={y}
              rx={10 + random(i + 300) * 80}
              ry={2 + i / 30}
              fill={glow}
              opacity={
                (beacon || boat ? 0.2 : 0.53) *
                (0.7 + 0.3 * Math.sin(t * 3 + i))
              }
            />
          );
        })}
      </g>
      {beacon && (
        <g transform="translate(340 630)">
          <path
            d="M-340 352 L-155 393 -70 372 122 385 185 447 215 456 298 510 -340 554Z"
            fill="#0c1d36"
          />
          <path d="M-66 383 L-40 24 H40 L66 383Z" fill="#fff0ca" />
          <path
            d="M-48 109 H48 L54 194 H-54Z M-59 278 H59 L65 363 H-65Z"
            fill="#e25547"
          />
          <path d="M-40 25 H-7 L-13 383 H-66Z" fill="#102045" opacity=".52" />
          <path
            d="M-69 27 H69 V5 H-69Z M-49 -76 L0 -115 49 -76Z M-4 -105 V-151 H4 V-105Z"
            fill="#101c33"
          />
          <path
            d="M-37 6 V-72 H37 V6Z"
            fill="#fff1a7"
            stroke="#111937"
            strokeWidth="7"
          />
          <path
            d="M0 -30 L980 -194 V132Z"
            transform={`rotate(${-31 + 54 * progress} 0 -30)`}
            fill="url(#beam)"
          />
          <circle cy="-30" r="152" fill="url(#halo)" />
          <circle cy="-30" r="21" fill="#fffee1" />
          {[75, 230, 314].map((y) => (
            <rect key={y} x="10" y={y} width="12" height="27" fill="#14223a" />
          ))}
        </g>
      )}
      {day &&
        series(5).map((i) => (
          <path
            key={i}
            d={`M-38 ${-12 + Math.sin(t * 4 + i) * 12} Q-19 -15 0 0 Q18 -16 38 ${-12 + Math.sin(t * 4 + i) * 12}`}
            fill="none"
            stroke="#352a48"
            strokeWidth="5"
            transform={`translate(${94 + i * 109 + t * 72} ${530 - i * 27 + 51 * Math.cos(i) + t * 7}) scale(${0.55 + i * 0.08})`}
          />
        ))}
      {series(14).map((i) => {
        const y = horizon + 18 + i * i * 5.7;
        const path = series(58).map((k) => {
          const x = k * 20 - 20;
          return [
            x,
            y +
              (5 + i * 1.1) * Math.sin(x / (34 + i * 7) + t * 2 + i * 1.5) +
              5 * Math.cos(x / 31 - t),
          ];
        });
        return (
          <path
            key={i}
            d={`M${path.join(" L")} V1920 H-20Z`}
            fill="#061634"
            fillOpacity={0.04 + i * 0.008}
            stroke="#bce3e0"
            strokeOpacity={0.12 + i * 0.008}
            strokeWidth={2 + i * 0.16}
          />
        );
      })}
      {(boat || day) && (
        <PaperBoat
          t={t}
          x={boat ? 437 + progress * 210 : 330 + progress * 150}
          y={boat ? 1150 : 1265}
          size={boat ? 1.06 : 0.32}
        />
      )}
      {series(170).map((i) => (
        <path
          key={i}
          d={`M${random(i) * 1180 - 70 + 20 * Math.sin(t + i)} ${horizon + random(411 + i) * (1900 - horizon)}h${random(i + 121) * 56 + 9}`}
          stroke="#e0fbef"
          strokeWidth={2 + random(i + 111)}
          opacity={0.09 + 0.08 * Math.sin(i + t * 2)}
        />
      ))}
    </svg>
  );
};

const Title = ({ title }: { title: string }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Interactive.Div
      name="片名"
      style={{
        position: "absolute",
        top: 184,
        width: "100%",
        textAlign: "center",
        fontFamily: "Songti SC, serif",
        fontSize: Math.min(140, 866 / Math.min(8, title.length) / 1.12),
        letterSpacing: ".12em",
        color: "#fff5d5",
        opacity: interpolate(frame, [0, 0.6 * fps], [0, 1], {
          extrapolateRight: "clamp",
        }),
        translate: interpolate(frame, [0, 0.8 * fps], ["0px 30px", "0px 0px"], {
          extrapolateRight: "clamp",
        }),
      }}
    >
      {title.length > 8 ? (
        <>
          {title.slice(0, 8)}
          <br />
          {title.slice(8)}
        </>
      ) : (
        title
      )}
      <div style={{ fontSize: 35, marginTop: 30, letterSpacing: 10 }}>
        {" "}
        ─── ✦ ───{" "}
      </div>
    </Interactive.Div>
  );
};

const Photograph = ({
  image,
  index,
  style,
}: {
  image: string;
  index: number;
  style?: ShotProps["style"];
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = frame / Math.max(1, durationInFrames - 1);
  const move = index % 3;
  let scale = move === 0 ? 1 + t * 0.1 : move === 1 ? 1.14 : 1.09 - t * 0.09;
  let x = move === 1 ? 5 - 10 * t : 0;
  if (style === "travel") {
    scale = 1.16;
    x = (index % 2 ? -1 : 1) * (6 - 12 * t);
  } else if (style === "event") {
    x = 0;
    scale = 1 + 0.13 * (1 - (1 - t) ** 5);
  } else if (style === "product" || style === "documentary") {
    x = 0;
    scale =
      style === "documentary"
        ? 1 + 0.03 * t
        : 1 + (move === 1 ? 0.15 : 0.05) * t;
  }
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Img
        src={staticFile(image)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `translateX(${x}%) scale(${scale})`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `linear-gradient(${index === 0 ? "#0e160f99" : "transparent"}, transparent 36%, transparent 58%, #100e0b99 88%)`,
        }}
      />
    </AbsoluteFill>
  );
};

export const Shot = ({ title, scene, index, image, style }: ShotProps) => (
  <AbsoluteFill style={{ background: "#081434" }}>
    {image ? (
      <Photograph image={image} index={index} style={style} />
    ) : (
      <Coast scene={scene} index={index} />
    )}
    {index === 0 && <Title title={title} />}
  </AbsoluteFill>
);

import {
  AbsoluteFill,
  Img,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Framing = {
  id: string;
  x: number;
  y: number;
  start: number;
  end: number;
  pan?: number;
  caption?: string;
  place?: string;
};

// Anchor the crop and zoom to the same point in the full photograph.
const shots: Framing[] = [
  { id: "U01", place: "苏州街市", x: 50, y: 55, start: 1, end: 1.115 },
  { id: "U02", place: "山塘街", x: 29, y: 75, start: 1.095, end: 1, pan: 7 },
  { id: "U03", x: 7, y: 56, start: 1, end: 1.14, caption: "先是一声车铃。" },
  {
    id: "U04",
    place: "常熟",
    x: 55,
    y: 55,
    start: 1.16,
    end: 1,
    caption: "接着，一扇门开了。",
  },
  { id: "U05", x: 9, y: 26, start: 1.02, end: 1.11, pan: 10 },
  { id: "U05", x: 87, y: 70, start: 1.24, end: 1.12, pan: -7 },
  { id: "U06", x: 4, y: 39, start: 1.2, end: 1, pan: 40 },
  { id: "U07", x: 68, y: 67, start: 2.23, end: 2.38, caption: "卖糕的，早。" },
  {
    id: "U07",
    x: 34,
    y: 54,
    start: 1.15,
    end: 1,
    pan: -34,
    caption: "买糕的，也早。",
  },
];

const Photograph = ({
  shot,
  src,
  theme,
}: {
  shot: Framing;
  src: string;
  theme: string;
}) => {
  const frame = useCurrentFrame();
  const t = frame / Math.max(1, useVideoConfig().durationInFrames - 1);
  const position = `${shot.x + (shot.pan ?? 0) * t}% ${shot.y}%`;
  const opening = shot === shots[0];
  const closing = shot === shots[shots.length - 1];
  const fade = Math.min(1, Math.max(0, (frame - 4) / 11), (1 - t) * 9);
  return (
    <AbsoluteFill
      style={{
        overflow: "hidden",
        opacity: closing ? Math.min(1, (1 - t) * 7) : 1,
      }}
    >
      <Img
        src={staticFile(src)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          objectPosition: position,
          transformOrigin: position,
          transform: `scale(${shot.start + (shot.end - shot.start) * t})`,
          filter: "saturate(.88) contrast(1.04)",
        }}
      />
      {(shot.place || shot.caption) && (
        <AbsoluteFill
          style={{
            justifyContent: "flex-end",
            padding: "0 0 315px 84px",
            background:
              "linear-gradient(transparent 52%,rgba(12,13,9,.64) 86%,rgba(12,13,9,.42))",
            color: "#fff8e9",
            fontFamily: '"Songti SC",serif',
            fontWeight: 900,
            fontSize: opening ? 110 : 77,
            letterSpacing: 3,
            textShadow: "0 3px 14px #0006",
          }}
        >
          <div
            style={{
              opacity: fade,
              transform: `translateY(${(1 - fade) * 20}px)`,
            }}
          >
            {shot.place && (
              <div
                style={{
                  fontFamily: '"PingFang SC",sans-serif',
                  fontWeight: 500,
                  letterSpacing: 8,
                  fontSize: 42,
                  marginBottom: 20,
                }}
              >
                {shot.place}
              </div>
            )}
            {opening ? theme : shot.caption}
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

type Props = {
  frames: number;
  theme: string;
  stills: Record<string, string>;
  video: { id: string; at: number; in: number; out: number; purpose: string }[];
};

export const PhotoEssay = ({ theme, stills, video }: Props) => {
  if (
    video.length !== shots.length ||
    video.some((row, i) => row.id !== shots[i].id || !stills[row.id])
  ) {
    throw new Error("请核对苏州摄影版的选镜编号和分镜顺序");
  }
  return (
    <AbsoluteFill style={{ backgroundColor: "#100f0d" }}>
      {video.map((row, i) => (
        <Sequence
          key={row.at}
          from={row.at}
          durationInFrames={row.out - row.in}
          name={row.purpose}
        >
          <Photograph shot={shots[i]} src={stills[row.id]} theme={theme} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

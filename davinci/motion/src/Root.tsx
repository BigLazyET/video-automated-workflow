import { PhotoEssay } from "./PhotoEssay";
import photos from "../../examples/suzhou-photo/market.json";
import { Fengmen } from "./Fengmen";
import market from "../../examples/fengmen/market.json";
import { Composition } from "remotion";
import { Shot, type ShotProps } from "./Composition";

const preview: ShotProps = {
  title: "海上来信",
  scene: "moon",
  index: 0,
  frames: 84,
};

export const RemotionRoot = () => (
  <>
    <Composition
      id="Shot"
      component={Shot}
      width={1080}
      height={1920}
      fps={24}
      durationInFrames={84}
      defaultProps={preview}
      calculateMetadata={({ props }) => ({ durationInFrames: props.frames })}
    />
    <Composition
      id="Fengmen"
      calculateMetadata={({ props }) => ({ durationInFrames: props.frames })}
      component={Fengmen}
      width={1080}
      height={1920}
      fps={24}
      durationInFrames={market.output.frames}
      defaultProps={{
        video: market.video,
        theme: market.theme,
        frames: market.output.frames,
      }}
    />
    <Composition
      id="PhotoEssay"
      component={PhotoEssay}
      width={photos.output.width}
      height={photos.output.height}
      fps={photos.output.fps}
      durationInFrames={photos.output.frames}
      calculateMetadata={({ props }) => ({ durationInFrames: props.frames })}
      defaultProps={{
        video: photos.video,
        theme: photos.theme,
        frames: photos.output.frames,
        stills: {
          U01: "shantang.jpg",
          U02: "suwater2.jpg",
          U03: "28916251.jpg",
          U04: "frumore10.jpg",
          U05: "fruit.jpg",
          U06: "37248396.jpg",
          U07: "19954017.jpg",
        },
      }}
    />
  </>
);

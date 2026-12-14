import React from "react";
import { Composition } from "remotion";
import { ActiveCustomScene } from "./generated/ActiveCustomScene";
import { DEFAULT_STYLE, VizoriseSceneProps } from "./design/tokens";

const defaultProps: VizoriseSceneProps = {
  scene_id: "dynamic_scene",
  title: "",
  objective: "",
  visual_metaphor: "",
  duration_frames: 240,
  fps: 30,
  style: DEFAULT_STYLE,
  beats: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="VizoriseCustomScene"
      component={ActiveCustomScene as unknown as React.FC<Record<string, unknown>>}
      durationInFrames={defaultProps.duration_frames}
      fps={defaultProps.fps}
      width={1920}
      height={1080}
      defaultProps={defaultProps as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => {
        const p = props as unknown as VizoriseSceneProps;
        return {
          durationInFrames: Math.max(30, Number(p.duration_frames) || 240),
          fps: Number(p.fps) || 30,
        };
      }}
    />
  );
};

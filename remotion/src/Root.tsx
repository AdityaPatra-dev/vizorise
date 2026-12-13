import React from "react";
import { Composition } from "remotion";
import { EditorialScene } from "./archetypes/EditorialScenes";
import { ActiveCustomScene } from "./generated/ActiveCustomScene";
import { DEFAULT_STYLE, VizoriseSceneProps } from "./design/tokens";

const defaultProps: VizoriseSceneProps = {
  scene_id: "scene_01_hook",
  title: "The Redundant Recomputation Problem",
  objective: "Show why autoregressive decoding recomputes past K/V vectors",
  visual_metaphor: "Token matrix highlighting redundant K/V work",
  duration_frames: 240,
  fps: 30,
  style: DEFAULT_STYLE,
  beats: [
    {
      beat_id: "b1",
      start_frame: 0,
      end_frame: 120,
      active_elements: ["hook_title", "token_grid"],
      element_states: { token_grid: "growing_redundant" },
      visual_intent: "Kinetic headline -> token matrix",
    },
    {
      beat_id: "b2",
      start_frame: 121,
      end_frame: 239,
      active_elements: ["token_grid"],
      element_states: { token_grid: "wasted_compute_highlighted" },
      visual_intent: "Zoom into redundant amber cells",
    },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="VizoriseScene"
        component={EditorialScene as unknown as React.FC<Record<string, unknown>>}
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
    </>
  );
};

import React from "react";
import { TransitionSeries, springTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { EditorialScene } from "./EditorialScenes";
import { VizoriseSceneProps } from "../design/tokens";

export interface VizoriseVideoProps {
  scenes: (VizoriseSceneProps & { transition_out?: string })[];
  transitionDurationFrames?: number;
}

export const VizoriseVideo: React.FC<VizoriseVideoProps> = ({
  scenes,
  transitionDurationFrames = 14,
}) => {
  const safeScenes = scenes && scenes.length > 0 ? scenes : [];
  if (safeScenes.length === 0) return null;

  return (
    <TransitionSeries>
      {safeScenes.map((scene, idx) => {
        const transType = scene.transition_out || (idx % 2 === 0 ? "slide" : "wipe");
        const timing = springTiming({
          config: { damping: 20, stiffness: 160 },
          durationInFrames: transitionDurationFrames,
        });
        const presentation =
          transType === "wipe"
            ? wipe({ direction: "from-right" })
            : transType === "fade"
              ? fade()
              : slide({ direction: idx % 2 === 0 ? "from-right" : "from-bottom" });

        return (
          <React.Fragment key={scene.scene_id || idx}>
            <TransitionSeries.Sequence durationInFrames={Math.max(30, scene.duration_frames || 180)}>
              <EditorialScene {...scene} />
            </TransitionSeries.Sequence>
            {idx < safeScenes.length - 1 && (
              <TransitionSeries.Transition
                presentation={presentation as any}
                timing={timing}
              />
            )}
          </React.Fragment>
        );
      })}
    </TransitionSeries>
  );
};

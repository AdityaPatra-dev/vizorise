import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export interface CameraKeyframe {
  frame: number;
  scale: number;
  translateX: number;
  translateY: number;
}

interface CameraViewportProps {
  keyframes: CameraKeyframe[];
  children: React.ReactNode;
}

export const CameraViewport: React.FC<CameraViewportProps> = ({
  keyframes,
  children,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (keyframes.length === 0) {
    return <>{children}</>;
  }

  let activeIdx = 0;
  for (let i = 0; i < keyframes.length; i++) {
    if (frame >= keyframes[i].frame) {
      activeIdx = i;
    }
  }

  const current = keyframes[activeIdx];
  const prev = activeIdx > 0 ? keyframes[activeIdx - 1] : current;
  const progress =
    activeIdx === 0
      ? 1
      : spring({
          frame: frame - current.frame,
          fps,
          config: { damping: 18, stiffness: 90, mass: 0.9 },
        });

  const scale = interpolate(progress, [0, 1], [prev.scale, current.scale]);
  const tx = interpolate(progress, [0, 1], [prev.translateX, current.translateX]);
  const ty = interpolate(progress, [0, 1], [prev.translateY, current.translateY]);

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
        transformOrigin: "center center",
      }}
    >
      {children}
    </div>
  );
};

import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type StageSlotName =
  | "main"
  | "dock_tl"
  | "dock_tr"
  | "dock_bl"
  | "dock_br"
  | "dock_top"
  | "dock_left"
  | "dock_right"
  | "hidden";

export interface StageSlotKeyframe {
  frame: number;
  slot: StageSlotName;
}

const SLOT_TRANSFORMS: Record<
  StageSlotName,
  { scale: number; x: number; y: number; opacity: number }
> = {
  main: { scale: 0.88, x: 0, y: 30, opacity: 1 },
  dock_tl: { scale: 0.50, x: -600, y: -255, opacity: 0.94 },
  dock_tr: { scale: 0.50, x: 600, y: -255, opacity: 0.94 },
  dock_bl: { scale: 0.50, x: -600, y: 305, opacity: 0.94 },
  dock_br: { scale: 0.50, x: 600, y: 305, opacity: 0.94 },
  dock_top: { scale: 0.58, x: 0, y: -270, opacity: 0.95 },
  dock_left: { scale: 0.58, x: -590, y: 30, opacity: 0.96 },
  dock_right: { scale: 0.58, x: 590, y: 30, opacity: 0.96 },
  hidden: { scale: 0.85, x: 0, y: 30, opacity: 0 },
};

interface StageSlotProps {
  keyframes: StageSlotKeyframe[];
  children: React.ReactNode;
}

/**
 * Choreographs an element inside the 1920x1080 safe stage by smoothly
 * maximizing it in "main", minimizing/docking it to a corner/side, or hiding it.
 */
export const StageSlot: React.FC<StageSlotProps> = ({ keyframes, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (!keyframes || keyframes.length === 0) {
    return (
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          pointerEvents: "none",
        }}
      >
        {children}
      </div>
    );
  }

  const sorted = [...keyframes].sort((a, b) => a.frame - b.frame);
  const startAtZero = sorted[0].frame <= 0;
  let scale = startAtZero
    ? (SLOT_TRANSFORMS[sorted[0].slot] || SLOT_TRANSFORMS.main).scale
    : SLOT_TRANSFORMS.hidden.scale;
  let x = startAtZero
    ? (SLOT_TRANSFORMS[sorted[0].slot] || SLOT_TRANSFORMS.main).x
    : SLOT_TRANSFORMS.hidden.x;
  let y = startAtZero
    ? (SLOT_TRANSFORMS[sorted[0].slot] || SLOT_TRANSFORMS.main).y
    : SLOT_TRANSFORMS.hidden.y;
  let opacity = startAtZero
    ? (SLOT_TRANSFORMS[sorted[0].slot] || SLOT_TRANSFORMS.main).opacity
    : 0;

  for (let i = startAtZero ? 1 : 0; i < sorted.length; i++) {
    const kf = sorted[i];
    if (frame < kf.frame) {
      break;
    }
    const target = SLOT_TRANSFORMS[kf.slot] || SLOT_TRANSFORMS.main;
    const p = spring({
      frame: frame - kf.frame,
      fps,
      config: { damping: 18, stiffness: 85, mass: 0.9 },
    });
    scale = interpolate(p, [0, 1], [scale, target.scale]);
    x = interpolate(p, [0, 1], [x, target.x]);
    y = interpolate(p, [0, 1], [y, target.y]);
    opacity = interpolate(p, [0, 1], [opacity, target.opacity]);
  }

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        opacity,
        transform: `translate(${x}px, ${y}px) scale(${scale})`,
        transformOrigin: "center center",
        pointerEvents: "none",
      }}
    >
      {children}
    </div>
  );
};

export interface CameraKeyframe {
  frame: number;
  scale: number;
  translateX: number;
  translateY: number;
}

interface CameraViewportProps {
  keyframes?: CameraKeyframe[];
  children: React.ReactNode;
}

/** Safe full-frame stage wrapper (never crops content off-screen). */
export const CameraViewport: React.FC<CameraViewportProps> = ({ children }) => {
  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      {children}
    </div>
  );
};

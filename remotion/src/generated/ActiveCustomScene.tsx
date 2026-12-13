import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { CameraViewport } from "../components/CameraViewport";
import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";
import {
  DeviceMockup,
  EditorialSpreadLayout,
  GaugeMeter,
  PersonAtDesk,
  ServerRack,
} from "../illustrations/EditorialKit";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const style = { ...DEFAULT_STYLE, ...(props.style || {}) };
  const b1Start = props.beats?.[1]?.start_frame ?? Math.floor(props.duration_frames * 0.5);

  const typingProgress = safeInterpolate(frame, 10, b1Start, 0.05, 1);
  const gaugeVal = safeInterpolate(frame, b1Start, props.duration_frames - 15, 0.15, 0.85);
  const isShrug = frame >= b1Start + 35;

  const keyframes = [
    { frame: 0, scale: 1.0, translateX: 0, translateY: 0 },
    { frame: b1Start, scale: 1.05, translateX: -20, translateY: 0 },
  ];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: style.bg_color,
        fontFamily: style.font_sans,
        color: style.text_primary,
        padding: 72,
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 40,
          left: 72,
          fontSize: 28,
          fontWeight: 600,
          color: style.text_muted,
        }}
      >
        {props.title}
      </div>

      <CameraViewport keyframes={keyframes}>
        <EditorialSpreadLayout
          style={style}
          left={
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 20 }}>
              <PersonAtDesk pose={isShrug ? "shrug" : "typing"} label="Sam · App Dev" />
              <div
                style={{
                  padding: "12px 20px",
                  borderRadius: 10,
                  backgroundColor: style.surface_color,
                  border: `1px solid ${style.accent_primary}`,
                  color: style.accent_primary,
                  fontFamily: style.font_mono,
                  fontSize: 20,
                }}
              >
                {isShrug ? "? cost per token" : "API -> pay per token"}
              </div>
            </div>
          }
          center={
            <DeviceMockup
              appTitle="Study Helper"
              promptText="Why is KV caching fast?"
              streamingText="Because past Key and Value vectors stay in GPU memory instead of recomputing every token."
              progress={typingProgress}
              style={style}
            />
          }
          right={
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 24 }}>
              <ServerRack powered={true} label="H100 Cluster" load={gaugeVal} />
              <GaugeMeter
                value={gaugeVal}
                readout={`${(gaugeVal * 1.0).toFixed(2)} GW`}
                maxLabel="1 GW"
                subtitle="cluster power draw"
              />
            </div>
          }
        />
      </CameraViewport>
    </AbsoluteFill>
  );
};

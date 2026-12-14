import React from "react";
import { useCurrentFrame } from "remotion";
import { CameraViewport } from "../components/CameraViewport";
import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";
import {
  AnimatedWire,
  CodeWindow,
  DataTableCard,
  DatabaseCylinder,
  EditorialBackdrop,
  LoadBalancerNode,
  RingGauge,
  ServerRack,
  SharedStoreBar,
  StepperPills,
  UnitGrid,
} from "../illustrations/EditorialKit";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const style = { ...DEFAULT_STYLE, ...(props.style || {}) };
  const isCachePhase = frame >= 90;

  const cpuVal = isCachePhase
    ? safeInterpolate(frame, 90, 160, 96, 38)
    : safeInterpolate(frame, 0, 90, 48, 96);

  const latencyVal = isCachePhase ? 0.16 : 0.85;
  const activeLine = frame < 45 ? 4 : frame < 90 ? 5 : 8;

  const keyframes = [
    { frame: 0, scale: 1.0, translateX: 0, translateY: 0 },
    { frame: 90, scale: 1.02, translateX: -10, translateY: 0 },
  ];

  return (
    <EditorialBackdrop style={style}>
      <CameraViewport keyframes={keyframes}>
        <div
          style={{
            position: "relative",
            width: 1824,
            height: 980,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          {/* Organic editorial serif title + stepper pills */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 12px" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 20 }}>
              <span
                style={{
                  fontFamily: style.font_serif || "Georgia, serif",
                  fontSize: 48,
                  fontWeight: 700,
                  color: style.text_primary,
                  letterSpacing: "-0.015em",
                }}
              >
                {isCachePhase ? "With KV Cache ·" : "Two wastes ·"}
              </span>
              <span
                style={{
                  fontFamily: style.font_serif || "Georgia, serif",
                  fontSize: 48,
                  fontWeight: 400,
                  color: style.text_muted,
                }}
              >
                {isCachePhase ? "read once, stream forever" : "one busy GPU"}
              </span>
            </div>

            <StepperPills
              steps={[
                { num: 1, label: "recompute" },
                { num: 2, label: "kv cache" },
              ]}
              activeIndex={isCachePhase ? 1 : 0}
              accent={style.accent_primary}
            />
          </div>

          {/* Main borderless stage */}
          <div style={{ position: "relative", width: 1824, height: 890 }}>
            {/* Concurrent multi-stream animated curved SVG wires */}
            <svg
              width="1824"
              height="890"
              viewBox="0 0 1824 890"
              style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 1 }}
            >
              <AnimatedWire
                d="M 670 360 C 760 360, 780 390, 860 390"
                color="#f59e0b"
                frame={frame}
                packetLabel="token_id"
                packetColor="#f59e0b"
                packetStartFrame={0}
                packetEndFrame={55}
                repeatFrames={52}
              />
              <AnimatedWire
                d="M 960 390 C 1030 390, 1030 210, 1110 210"
                color="#38bdf8"
                frame={frame}
                packetLabel="Q · K^T"
                packetColor="#38bdf8"
                packetStartFrame={8}
                packetEndFrame={62}
                repeatFrames={56}
              />
              <AnimatedWire
                d="M 960 390 C 1030 390, 1030 560, 1110 560"
                color="#a855f7"
                frame={frame}
                packetLabel={isCachePhase ? "cache hit" : "recompute"}
                packetColor={isCachePhase ? "#22c55e" : "#ef4444"}
                packetStartFrame={12}
                packetEndFrame={68}
                repeatFrames={58}
              />
              <AnimatedWire
                d="M 1310 190 C 1410 190, 1420 450, 1500 450"
                color="#22c55e"
                frame={frame}
                packetLabel={isCachePhase ? "HBM hit" : "write K,V"}
                packetColor="#22c55e"
                packetStartFrame={15}
                packetEndFrame={75}
                repeatFrames={60}
              />
              <AnimatedWire
                d="M 1310 560 C 1400 560, 1420 490, 1500 490"
                color="#2dd4bf"
                frame={frame}
                dashed
                packetLabel="reuse"
                packetColor="#2dd4bf"
                packetStartFrame={5}
                packetEndFrame={65}
                repeatFrames={54}
              />
            </svg>

            {/* Left: CodeWindow + RingGauges */}
            <div style={{ position: "absolute", left: 8, top: 28, zIndex: 2, display: "flex", flexDirection: "column", gap: 32 }}>
              <CodeWindow
                filename="decode · pseudocode"
                activeLine={activeLine}
                width={570}
                style={style}
                lines={[
                  { num: 1, text: "def decode_next_token(prompt, cache):" },
                  { num: 2, text: "  q = W_q(last_token)" },
                  { num: 3, text: "  k_new, v_new = W_kv(last_token)" },
                  { num: 4, text: "  if cache.empty():", dim: isCachePhase },
                  { num: 5, text: "    K, V = recompute_all(prompt)", dim: isCachePhase },
                  { num: 6, text: "  else:" },
                  { num: 7, text: "    K, V = cache.append(k_new, v_new)", diff: isCachePhase ? "add" : null },
                  { num: 8, text: "  return softmax(q @ K.T) @ V" },
                ]}
              />

              <div style={{ display: "flex", alignItems: "center", gap: 46, paddingLeft: 28 }}>
                <RingGauge
                  value={latencyVal}
                  readout={isCachePhase ? "18 ms" : "3.0 s"}
                  previousReadout={isCachePhase ? "3.0 s" : undefined}
                  label="latency"
                  color={isCachePhase ? "#22c55e" : "#f59e0b"}
                />
                <RingGauge
                  value={isCachePhase ? 0.86 : 0.28}
                  readout={isCachePhase ? "140 /s" : "18 /s"}
                  label="throughput"
                  color="#38bdf8"
                />
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  <span style={{ fontFamily: style.font_mono, fontSize: 15, color: style.text_muted }}>
                    KV PAGES
                  </span>
                  <UnitGrid total={24} active={isCachePhase ? 20 : 6} columns={8} color="#22c55e" size={14} />
                </div>
              </div>
            </div>

            {/* Center: Token crowd + LoadBalancer + Worker nodes */}
            <div style={{ position: "absolute", left: 615, top: 315, zIndex: 2 }}>
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
                <UnitGrid total={20} active={16} columns={5} shape="circle" color="#9ca3af" size={14} />
                <span style={{ fontFamily: style.font_mono, fontSize: 15, color: style.text_muted }}>
                  4,096 tokens
                </span>
              </div>
            </div>

            <div style={{ position: "absolute", left: 860, top: 345, zIndex: 2 }}>
              <LoadBalancerNode label="KV router" active />
            </div>

            <div style={{ position: "absolute", left: 1085, top: 75, zIndex: 2 }}>
              <ServerRack powered label="Worker 1 · Prefill" load={0.75} />
            </div>

            <div style={{ position: "absolute", left: 1085, top: 430, zIndex: 2 }}>
              <ServerRack powered label="Worker 2 · Decode" load={isCachePhase ? 0.5 : 1.0} />
            </div>

            {/* Right: DataTableCard + DatabaseCylinder + SharedStoreBar */}
            <div style={{ position: "absolute", right: 20, top: 18, zIndex: 2 }}>
              <DataTableCard
                badge="attention_ops"
                headers={["operation", "cost"]}
                width={420}
                style={style}
                rows={[
                  { cells: ["recompute K, V", "O(N²)"], active: !isCachePhase, dim: isCachePhase },
                  { cells: ["append 1 token", "O(1)"], active: isCachePhase, dim: !isCachePhase },
                  { cells: ["read HBM cache", "O(N)"], active: isCachePhase },
                ]}
              />
            </div>

            <div style={{ position: "absolute", right: 48, top: 390, zIndex: 2 }}>
              <DatabaseCylinder label="HBM KV Store" cpuPercent={cpuVal} />
            </div>

            <div style={{ position: "absolute", right: 24, bottom: 32, zIndex: 2 }}>
              <SharedStoreBar
                storeName="kv_cache"
                keyValue={isCachePhase ? "seq[0..N] → HBM hit" : "empty → recomputing"}
                caption="persistent GPU memory"
                accent={isCachePhase ? "#22c55e" : "#f59e0b"}
              />
            </div>
          </div>
        </div>
      </CameraViewport>
    </EditorialBackdrop>
  );
};

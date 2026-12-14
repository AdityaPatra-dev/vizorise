import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { CameraViewport } from "../components/CameraViewport";
import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";
import {
  AnnotatedFormula,
  AnimatedWire,
  BarSeries,
  CodeWindow,
  DataTableCard,
  DatabaseCylinder,
  EditorialBackdrop,
  FlowConnector,
  HatchedBar,
  LegendPill,
  LoadBalancerNode,
  RingGauge,
  ScatterPlot,
  ServerRack,
  SharedStoreBar,
  StepperPills,
  UnitGrid,
} from "../illustrations/EditorialKit";

export interface BeatState {
  activeBeatIdx: number;
  currentBeat: VizoriseSceneProps["beats"][number] | undefined;
  firstSeenBeat: Record<string, number>;
  currentStates: Record<string, string>;
  isMounted: (id: string, fallbackBeat?: number) => boolean;
  mountFrame: (id: string, fallbackBeat?: number) => number;
}

export function useBeatState(
  beats: VizoriseSceneProps["beats"],
  frame: number
): BeatState {
  const safeBeats = beats || [];
  const found = safeBeats.findIndex((b) => frame >= b.start_frame && frame <= b.end_frame);
  const activeBeatIdx = found >= 0 ? found : frame > (safeBeats[safeBeats.length - 1]?.end_frame ?? 0) ? Math.max(0, safeBeats.length - 1) : 0;
  const currentBeat = safeBeats[activeBeatIdx] || safeBeats[0];

  const firstSeenBeat: Record<string, number> = {};
  const currentStates: Record<string, string> = {};
  safeBeats.forEach((b, idx) => {
    if (idx <= activeBeatIdx) {
      (b.active_elements || []).forEach((id) => {
        if (firstSeenBeat[id] === undefined) firstSeenBeat[id] = idx;
      });
      Object.entries(b.element_states || {}).forEach(([k, v]) => {
        currentStates[k] = v;
      });
    }
  });

  const mountFrame = (id: string, fallbackBeat = 0): number => {
    const bIdx = firstSeenBeat[id] !== undefined ? firstSeenBeat[id] : fallbackBeat;
    const clamped = Math.min(Math.max(0, bIdx), Math.max(0, safeBeats.length - 1));
    return safeBeats[clamped]?.start_frame ?? 0;
  };

  const isMounted = (id: string, fallbackBeat = 0): boolean => {
    if (firstSeenBeat[id] !== undefined) return true;
    return frame >= mountFrame(id, fallbackBeat);
  };

  return { activeBeatIdx, currentBeat, firstSeenBeat, currentStates, isMounted, mountFrame };
}

const KineticHeadline: React.FC<{
  text: string;
  highlightWord: string;
  style: VizoriseSceneProps["style"];
}> = ({ text, highlightWord, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const words = text.split(" ");

  return (
    <div
      style={{
        width: 1740,
        padding: "54px 64px",
        borderRadius: 20,
        border: `1.5px dashed ${style.border_color}`,
        backgroundColor: "rgba(38, 38, 38, 0.48)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 32,
      }}
    >
      <LegendPill label="Core Insight" color={style.accent_primary} active />
      <div
        style={{
          fontFamily: style.font_serif || "Georgia, serif",
          fontSize: 84,
          fontWeight: 700,
          letterSpacing: "-0.02em",
          color: style.text_primary,
          opacity: interpolate(enter, [0, 1], [0, 1]),
          transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px)`,
          textAlign: "center",
          maxWidth: 1540,
          lineHeight: 1.18,
        }}
      >
        {words.map((w, i) => {
          const isHit = highlightWord && w.toLowerCase().includes(highlightWord.toLowerCase());
          return (
            <span
              key={i}
              style={{
                color: isHit ? style.accent_primary : style.text_primary,
                marginRight: 22,
                display: "inline-block",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 24, opacity: 0.9 }}>
        <UnitGrid total={24} active={18} columns={24} color={style.accent_primary} size={16} />
      </div>
    </div>
  );
};

const TokenMatrixSim: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beatStartFrame: number;
  zoomedIn: boolean;
}> = ({ style, payload, beatStartFrame, zoomedIn }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const tokens: string[] = payload.tokens || payload.items || ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5", "Step 6"];
  const localFrame = Math.max(0, frame - beatStartFrame);
  const activeStep = Math.min(
    tokens.length,
    Math.floor(
      interpolate(localFrame, [0, Math.max(30, fps * 4.5)], [1, tokens.length + 0.9], {
        extrapolateRight: "clamp",
      })
    )
  );

  return (
    <div style={{ width: 1560, display: "flex", flexDirection: "column", gap: 32, alignItems: "center" }}>
      <div style={{ width: "100%", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span
          style={{
            fontFamily: style.font_mono,
            fontSize: 28,
            color: style.text_muted,
            letterSpacing: "0.05em",
            textTransform: "uppercase",
          }}
        >
          {payload.subtitle || "Sequential Processing"}
        </span>
        <span
          style={{
            fontFamily: style.font_mono,
            fontSize: 26,
            padding: "8px 20px",
            borderRadius: 8,
            border: `1px solid ${zoomedIn ? style.accent_primary : style.border_color}`,
            backgroundColor: style.surface_color,
            color: zoomedIn ? style.accent_primary : style.text_primary,
          }}
        >
          {zoomedIn ? (payload.zoom_badge || "Quadratic Growth O(N²)") : `step ${activeStep} / ${tokens.length}`}
        </span>
      </div>

      <div
        style={{
          width: "100%",
          padding: "36px 48px",
          borderRadius: 16,
          backgroundColor: style.surface_color,
          border: `1px solid ${style.border_color}`,
          display: "flex",
          flexDirection: "column",
          gap: 14,
        }}
      >
        {tokens.map((tok, rowIdx) => {
          const visible = rowIdx < activeStep;
          return (
            <div
              key={rowIdx}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 20,
                opacity: visible ? 1 : 0.14,
              }}
            >
              <div
                style={{
                  width: 140,
                  fontFamily: style.font_mono,
                  fontSize: 26,
                  color: rowIdx === activeStep - 1 ? style.accent_primary : style.text_muted,
                  textAlign: "right",
                }}
              >
                {tok}
              </div>
              <div style={{ flex: 1, display: "flex", gap: 12 }}>
                {tokens.map((_, colIdx) => {
                  const isCausal = colIdx <= rowIdx && visible;
                  const isRedundant = isCausal && colIdx < rowIdx;
                  const bg = !isCausal
                    ? "transparent"
                    : isRedundant
                      ? zoomedIn
                        ? style.accent_primary
                        : "rgba(245, 158, 11, 0.36)"
                      : style.semantic_palette.q || "#38bdf8";
                  return (
                    <div
                      key={colIdx}
                      style={{
                        flex: 1,
                        height: 44,
                        borderRadius: 6,
                        border: `1px solid ${isCausal ? (isRedundant ? style.accent_primary : "#38bdf8") : style.border_color}`,
                        backgroundColor: bg,
                      }}
                    />
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom progress scrubber */}
      <div style={{ width: "100%", display: "flex", alignItems: "center", gap: 16 }}>
        <span style={{ fontFamily: style.font_mono, fontSize: 20, color: style.text_muted }}>
          step 1
        </span>
        <div style={{ flex: 1, display: "flex", gap: 6 }}>
          {tokens.map((_, idx) => (
            <div
              key={idx}
              style={{
                flex: 1,
                height: 10,
                borderRadius: 4,
                backgroundColor: idx < activeStep ? style.accent_primary : style.border_color,
              }}
            />
          ))}
        </div>
        <span style={{ fontFamily: style.font_mono, fontSize: 20, color: style.text_muted }}>
          step {tokens.length}
        </span>
      </div>
    </div>
  );
};

const FormulaSubstitution: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beats: VizoriseSceneProps["beats"];
}> = ({ style, payload, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bs = useBeatState(beats, frame);
  const b1 = bs.mountFrame("formula_num", 1);
  const b2 = bs.mountFrame("formula_tags", 2);
  const showNum = bs.isMounted("formula_num", 1);
  const showTags = bs.isMounted("formula_tags", 2);

  const numReveal = spring({ frame: Math.max(0, frame - b1), fps, config: { damping: 18 } });
  const tagsReveal = spring({ frame: Math.max(0, frame - b2), fps, config: { damping: 18 } });

  const tags: string[] = payload.tags || [
    "INT8 / FP8 Quantization",
    "Sliding Window Attention",
    "PagedAttention (vLLM)",
  ];

  return (
    <div
      style={{
        width: 1800,
        display: "grid",
        gridTemplateColumns: "1.45fr auto 0.85fr",
        gap: 28,
        alignItems: "center",
      }}
    >
      <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
        <div
          style={{
            fontFamily: style.font_serif || "Georgia, serif",
            fontSize: 52,
            fontWeight: 700,
            color: style.text_primary,
            letterSpacing: "-0.015em",
            lineHeight: 1.15,
          }}
        >
          {payload.title || "Formula Breakdown"}
        </div>
        <div
          style={{
            fontFamily: style.font_mono,
            fontSize: 22,
            color: style.text_muted,
            textTransform: "uppercase",
            letterSpacing: "0.06em",
          }}
        >
          {payload.subtitle || "Symbolic & Numerical Substitution"}
        </div>

        {/* Symbolic equation card */}
        <div
          style={{
            padding: "36px 44px",
            borderRadius: 16,
            backgroundColor: style.surface_color,
            border: `1.5px solid ${style.border_color}`,
            display: "flex",
            flexDirection: "column",
            gap: 24,
          }}
        >
          <div style={{ fontFamily: style.font_mono, fontSize: 38, color: style.text_primary }}>
            {payload.formula_sym || "y = f(x)"}
          </div>

          <div
            style={{
              height: 2,
              backgroundColor: style.border_color,
              width: "100%",
            }}
          />

          <div
            style={{
              fontFamily: style.font_mono,
              fontSize: 40,
              fontWeight: 700,
              color: style.accent_primary,
              opacity: frame >= b1 ? interpolate(numReveal, [0, 1], [0, 1]) : 0.15,
              transform: `translateY(${frame >= b1 ? interpolate(numReveal, [0, 1], [16, 0]) : 0}px)`,
            }}
          >
            {payload.formula_num || "Substituted Values"}
          </div>
        </div>

        {/* Optimization technique pills */}
        <div
          style={{
            display: "flex",
            gap: 18,
            opacity: frame >= b2 ? interpolate(tagsReveal, [0, 1], [0, 1]) : 0.15,
            transform: `translateY(${frame >= b2 ? interpolate(tagsReveal, [0, 1], [18, 0]) : 0}px)`,
          }}
        >
          {tags.map((t, i) => (
            <div
              key={i}
              style={{
                flex: 1,
                padding: "22px 24px",
                borderRadius: 14,
                backgroundColor: style.surface_color,
                border: `1.5px solid ${i === 2 ? style.accent_primary : style.border_color}`,
                fontFamily: style.font_sans,
                fontSize: 24,
                fontWeight: 600,
                color: i === 2 ? style.accent_primary : style.text_primary,
                textAlign: "center",
              }}
            >
              {t}
            </div>
          ))}
        </div>
      </div>

      <FlowConnector label="footprint" color={style.accent_primary} width={96} />

      <div
        style={{
          padding: "28px 30px",
          borderRadius: 18,
          border: `1.5px dashed ${style.accent_primary}`,
          backgroundColor: "rgba(24, 24, 24, 0.78)",
          display: "flex",
          flexDirection: "column",
          gap: 22,
        }}
      >
        <LegendPill label={payload.panel_badge || "Impact"} color={style.accent_primary} active />
        <HatchedBar
          label={payload.bar_1_label || "Baseline"}
          valueLabel={payload.bar_1_value || "High"}
          subCaption={payload.bar_1_sub || "before optimization"}
          fillRatio={0.86 * safeInterpolate(frame, 0, 45, 0.2, 1)}
          color={style.semantic_palette.k || "#a855f7"}
          maxWidth={360}
        />
        <HatchedBar
          label={payload.bar_2_label || "Optimized"}
          valueLabel={payload.bar_2_value || "Low"}
          subCaption={payload.bar_2_sub || "after optimization"}
          fillRatio={0.44 * safeInterpolate(frame, b1, b1 + 35, 0.2, 1)}
          color={style.semantic_palette.v || "#22c55e"}
          maxWidth={360}
        />
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <span style={{ fontFamily: style.font_mono, fontSize: 16, color: style.text_muted }}>
            {payload.grid_label || "ACTIVE UNITS"}
          </span>
          <UnitGrid total={36} active={Math.round(safeInterpolate(frame, 0, b1 + 40, 6, 28))} columns={12} color={style.accent_primary} size={18} />
        </div>
      </div>
    </div>
  );
};

const ComparisonSplit: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beats: VizoriseSceneProps["beats"];
}> = ({ style, payload, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bs = useBeatState(beats, frame);
  const b1 = bs.mountFrame("right_card", 1);
  const b2 = bs.mountFrame("highlight_note", 2);

  const rightEnter = spring({ frame: Math.max(0, frame - b1), fps, config: { damping: 16 } });
  const noteEnter = spring({ frame: Math.max(0, frame - b2), fps, config: { damping: 16 } });

  const left = payload.left_card || {
    badge: "WITHOUT KV CACHE",
    title: "O(N²) Recompute",
    metric: "Re-projects all past K, V",
    detail: "Compute grows quadratically with sequence length; stalls interactive decoding.",
  };
  const right = payload.right_card || {
    badge: "WITH KV CACHE",
    title: "O(N) Streaming",
    metric: "1 new Query per step",
    detail: "Past Keys & Values read from HBM; unlocks real-time token streaming.",
  };

  return (
    <div style={{ width: 1560, display: "flex", flexDirection: "column", gap: 36 }}>
      <div
        style={{
          fontFamily: style.font_mono,
          fontSize: 28,
          color: style.text_muted,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
        }}
      >
        {payload.subtitle || "Complexity & Throughput Impact"}
      </div>

      <div style={{ display: "flex", gap: 36 }}>
        {/* Left card */}
        <div
          style={{
            flex: 1,
            padding: 44,
            borderRadius: 18,
            backgroundColor: style.surface_color,
            border: `1px solid ${style.semantic_palette.warn || "#ef4444"}`,
            display: "flex",
            flexDirection: "column",
            gap: 20,
          }}
        >
          <span
            style={{
              fontFamily: style.font_mono,
              fontSize: 22,
              color: style.semantic_palette.warn || "#ef4444",
              letterSpacing: "0.06em",
            }}
          >
            {left.badge}
          </span>
          <div style={{ fontFamily: style.font_serif || "Georgia, serif", fontSize: 58, fontWeight: 700, color: style.text_primary }}>{left.title}</div>
          <div style={{ fontFamily: style.font_mono, fontSize: 30, color: style.text_muted }}>
            {left.metric}
          </div>
          <div style={{ fontSize: 28, color: style.text_muted, lineHeight: 1.45 }}>{left.detail}</div>
        </div>

        {/* Right card */}
        <div
          style={{
            flex: 1,
            padding: 44,
            borderRadius: 18,
            backgroundColor: style.surface_color,
            border: `2px solid ${style.accent_primary}`,
            display: "flex",
            flexDirection: "column",
            gap: 20,
            opacity: frame >= b1 ? interpolate(rightEnter, [0, 1], [0, 1]) : 0.2,
            transform: `translateY(${frame >= b1 ? interpolate(rightEnter, [0, 1], [24, 0]) : 0}px)`,
          }}
        >
          <span
            style={{
              fontFamily: style.font_mono,
              fontSize: 22,
              color: style.accent_primary,
              letterSpacing: "0.06em",
            }}
          >
            {right.badge}
          </span>
          <div style={{ fontFamily: style.font_serif || "Georgia, serif", fontSize: 58, fontWeight: 700, color: style.accent_primary }}>{right.title}</div>
          <div style={{ fontFamily: style.font_mono, fontSize: 30, color: style.text_primary }}>
            {right.metric}
          </div>
          <div style={{ fontSize: 28, color: style.text_primary, lineHeight: 1.45 }}>{right.detail}</div>
        </div>
      </div>

      <div
        style={{
          padding: "24px 36px",
          borderRadius: 12,
          backgroundColor: style.surface_color,
          border: `1px solid ${style.border_color}`,
          fontSize: 32,
          fontWeight: 600,
          color: style.text_primary,
          textAlign: "center",
          opacity: frame >= b2 ? interpolate(noteEnter, [0, 1], [0, 1]) : 0.15,
        }}
      >
        {payload.highlight_note || "Turns quadratic attention into linear streaming compute."}
      </div>
    </div>
  );
};

const EditorialQuote: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
}> = ({ style, payload }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 18 } });
  const quoteText: string = payload.quote_text || "";
  const highlightPhrase: string = payload.highlight_phrase || "";

  const parts = highlightPhrase
    ? quoteText.split(new RegExp(`(${highlightPhrase})`, "i"))
    : [quoteText];

  return (
    <div
      style={{
        width: 1460,
        padding: "56px 64px",
        borderRadius: 18,
        backgroundColor: style.surface_color,
        border: `1px solid ${style.border_color}`,
        borderLeft: `6px solid ${style.accent_primary}`,
        opacity: interpolate(enter, [0, 1], [0, 1]),
        transform: `translateY(${interpolate(enter, [0, 1], [20, 0])}px)`,
        display: "flex",
        flexDirection: "column",
        gap: 28,
      }}
    >
      <div style={{ fontFamily: style.font_serif || "Georgia, serif", fontSize: 46, lineHeight: 1.42, color: style.text_primary, fontWeight: 500 }}>
        {parts.map((part, idx) =>
          highlightPhrase && part.toLowerCase() === highlightPhrase.toLowerCase() ? (
            <span
              key={idx}
              style={{
                backgroundColor: "rgba(245, 158, 11, 0.22)",
                color: style.accent_primary,
                padding: "2px 10px",
                borderRadius: 6,
              }}
            >
              {part}
            </span>
          ) : (
            <span key={idx}>{part}</span>
          )
        )}
      </div>
      <div style={{ fontFamily: style.font_mono, fontSize: 24, color: style.text_muted }}>
        — {payload.quote_source || "Technical Takeaway"}
      </div>
    </div>
  );
};

interface FlowNodeSpec {
  id: string;
  kind?: "users" | "router" | "server" | "database";
  label?: string;
  mount_beat?: number;
  cpu?: number;
}

interface FlowWireSpec {
  from: string;
  to: string;
  label?: string;
  color?: string;
  mount_beat?: number;
  dashed?: boolean;
}

const AnimatedFlowchart: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beats: VizoriseSceneProps["beats"];
}> = ({ style, payload, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const activeBeatIdx = Math.max(
    0,
    beats.findIndex((b) => frame >= b.start_frame && frame <= b.end_frame)
  );
  const currentBeat = beats[activeBeatIdx] || beats[0];

  // Accumulate active_elements and element_states up to the current beat
  const firstSeenBeat: Record<string, number> = {};
  const currentStates: Record<string, string> = {};
  beats.forEach((b, idx) => {
    if (idx <= activeBeatIdx) {
      (b.active_elements || []).forEach((id) => {
        if (firstSeenBeat[id] === undefined) firstSeenBeat[id] = idx;
      });
      Object.entries(b.element_states || {}).forEach(([k, v]) => {
        currentStates[k] = v;
      });
    }
  });

  const nodes: FlowNodeSpec[] = payload.nodes || [
    { id: "clients", kind: "users", label: "Clients", mount_beat: 0 },
    { id: "limiter", kind: "router", label: "Rate Limiter", mount_beat: 1 },
    { id: "api", kind: "server", label: "API Server", mount_beat: 2 },
    { id: "store", kind: "database", label: "Redis Counter", mount_beat: 3 },
  ];
  const wires: FlowWireSpec[] = payload.wires || [
    { from: "clients", to: "limiter", label: "req/s", mount_beat: 1, color: "#f59e0b" },
    { from: "limiter", to: "api", label: "allow", mount_beat: 2, color: "#22c55e" },
    { from: "api", to: "store", label: "incr", mount_beat: 3, color: "#38bdf8" },
  ];

  const hasCode = Array.isArray(payload.code_lines) && payload.code_lines.length > 0;
  const layoutMode: string = payload.layout_mode || (hasCode ? "split_stage" : "pipeline");

  // Compute deterministic non-overlapping node centers
  const stageLeft = layoutMode === "split_stage" ? 650 : 140;
  const stageRight = 1620;
  const nodePositions: Record<string, { x: number; y: number }> = {};
  const count = Math.max(1, nodes.length);
  nodes.forEach((n, idx) => {
    const t = count === 1 ? 0.5 : idx / (count - 1);
    const x = Math.round(stageLeft + t * (stageRight - stageLeft));
    const y = count >= 4 && idx % 2 === 1 ? 370 : 470;
    nodePositions[n.id] = { x, y };
  });

  const getMountFrame = (id: string, explicitBeat?: number): number => {
    const bIdx =
      explicitBeat !== undefined
        ? explicitBeat
        : firstSeenBeat[id] !== undefined
          ? firstSeenBeat[id]
          : 0;
    const clampedIdx = Math.min(Math.max(0, bIdx), Math.max(0, beats.length - 1));
    return beats[clampedIdx]?.start_frame ?? 0;
  };

  const steps: string[] = payload.steps || beats.slice(0, 3).map((b) => b.beat_id.toUpperCase());
  const codeLines: any[] = payload.code_lines || [];
  const metrics: any[] = payload.metrics || [];
  const table = payload.table;
  const store = payload.store;

  const activeLine =
    payload.active_lines?.[activeBeatIdx] ??
    (codeLines.length > 0 ? Math.min(codeLines.length, activeBeatIdx + 2) : undefined);

  return (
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
      {/* Organic serif header + StepperPills */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 12px" }}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 18 }}>
          <span
            style={{
              fontFamily: style.font_serif || "Georgia, serif",
              fontSize: 48,
              fontWeight: 700,
              color: style.text_primary,
              letterSpacing: "-0.015em",
            }}
          >
            {payload.title || "System Flow"}
          </span>
          {payload.subtitle && payload.subtitle !== payload.title && (
            <span
              style={{
                fontFamily: style.font_serif || "Georgia, serif",
                fontSize: 34,
                color: style.text_muted,
              }}
            >
              · {payload.subtitle}
            </span>
          )}
        </div>
        <StepperPills
          steps={steps.map((s, i) => ({ num: i + 1, label: s }))}
          activeIndex={Math.min(steps.length - 1, activeBeatIdx)}
          accent={style.accent_primary}
        />
      </div>

      {/* Main borderless stage */}
      <div style={{ position: "relative", width: 1824, height: 890 }}>
        {/* Auto-routed animated Bezier wires */}
        <svg
          width="1824"
          height="890"
          viewBox="0 0 1824 890"
          style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 1 }}
        >
          {wires.map((w, idx) => {
            const p1 = nodePositions[w.from];
            const p2 = nodePositions[w.to];
            if (!p1 || !p2) return null;
            const mFrame = getMountFrame(w.to, w.mount_beat);
            if (frame < mFrame) return null;
            const dx = (p2.x - p1.x) * 0.45;
            const d = `M ${p1.x + 55} ${p1.y} C ${p1.x + 55 + dx} ${p1.y}, ${p2.x - 55 - dx} ${p2.y}, ${p2.x - 55} ${p2.y}`;
            return (
              <AnimatedWire
                key={`${w.from}-${w.to}-${idx}`}
                d={d}
                color={w.color || "#38bdf8"}
                frame={frame}
                packetLabel={w.label}
                packetColor={w.color || style.accent_primary}
                packetStartFrame={mFrame}
                packetEndFrame={mFrame + 55}
                repeatFrames={54 + idx * 4}
                dashed={w.dashed}
              />
            );
          })}
        </svg>

        {/* Optional Left Rail (CodeWindow + RingGauges) */}
        {layoutMode === "split_stage" && (
          <div
            style={{
              position: "absolute",
              left: 8,
              top: 28,
              zIndex: 2,
              display: "flex",
              flexDirection: "column",
              gap: 30,
            }}
          >
            {codeLines.length > 0 && (
              <CodeWindow
                filename={payload.code_filename || "handler · pseudocode"}
                activeLine={activeLine}
                width={560}
                style={style}
                lines={codeLines}
              />
            )}
            {metrics.length > 0 && (
              <div style={{ display: "flex", alignItems: "center", gap: 40, paddingLeft: 18 }}>
                {metrics.slice(0, 2).map((m: any, i: number) => {
                  const baseVal = Number(m.value ?? 0.6);
                  const liveVal =
                    baseVal * safeInterpolate(frame, 0, 40, 0.2, 1) +
                    Math.sin(frame * 0.09 + i * 1.5) * 0.045;
                  return (
                    <RingGauge
                      key={i}
                      value={liveVal}
                      readout={String(m.readout ?? "—")}
                      previousReadout={m.previous}
                      label={String(m.label ?? "metric")}
                      color={m.color || style.accent_primary}
                    />
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* Progressively mounted pipeline nodes */}
        {nodes.map((n) => {
          const pos = nodePositions[n.id];
          const mFrame = getMountFrame(n.id, n.mount_beat);
          const mounted = frame >= mFrame;
          const enter = spring({
            frame: Math.max(0, frame - mFrame),
            fps,
            config: { damping: 16, stiffness: 140 },
          });
          const stateStr = (currentStates[n.id] || "").toLowerCase();
          const isOverloaded = stateStr.includes("overload") || stateStr.includes("error") || stateStr.includes("limit");
          const isActive = (currentBeat?.active_elements || []).includes(n.id);
          const beatProgress = currentBeat
            ? safeInterpolate(frame, currentBeat.start_frame, Math.min(currentBeat.end_frame, currentBeat.start_frame + 28), 0, 1)
            : 1;
          const targetCpu = isOverloaded ? 96 : n.cpu ?? (isActive ? 72 : 42);
          const prevCpu = isOverloaded ? 72 : 42;
          const cpu = Math.round(prevCpu + (targetCpu - prevCpu) * beatProgress);
          const pulseCount = isOverloaded
            ? 20
            : Math.min(20, 10 + Math.round(((frame % 60) / 60) * 6) + (isActive ? 2 : 0));

          return (
            <div
              key={n.id}
              style={{
                position: "absolute",
                left: pos.x - 110,
                top: pos.y - 110,
                width: 220,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                zIndex: 2,
                opacity: mounted ? safeInterpolate(enter, 0, 1, 0, 1) : 0,
                transform: `scale(${mounted ? safeInterpolate(enter, 0, 1, 0.84, isActive ? 1.04 : 1) : 0.84})`,
              }}
            >
              {n.kind === "users" ? (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
                  <UnitGrid
                    total={20}
                    active={pulseCount}
                    columns={5}
                    shape="circle"
                    color={isOverloaded ? "#ef4444" : "#9ca3af"}
                    size={15}
                  />
                  <span style={{ fontFamily: style.font_mono, fontSize: 16, color: style.text_primary }}>
                    {n.label || "Clients"}
                  </span>
                </div>
              ) : n.kind === "router" ? (
                <LoadBalancerNode label={n.label || "Router"} active={!isOverloaded} />
              ) : n.kind === "database" ? (
                <DatabaseCylinder label={n.label || "Store"} cpuPercent={cpu} />
              ) : (
                <ServerRack powered={!isOverloaded} label={n.label || "Service"} load={cpu / 100} />
              )}
            </div>
          );
        })}

        {/* Optional DataTableCard top-right */}
        {table && (
          <div style={{ position: "absolute", right: 20, top: 18, zIndex: 2 }}>
            <DataTableCard
              badge={table.badge || "metrics"}
              headers={table.headers || ["key", "value"]}
              rows={(table.rows || []).map((r: any, rIdx: number) => ({
                ...r,
                active: rIdx === activeBeatIdx % Math.max(1, (table.rows || []).length),
              }))}
              width={420}
              style={style}
            />
          </div>
        )}

        {/* Optional SharedStoreBar bottom-right */}
        {store && (
          <div style={{ position: "absolute", right: 24, bottom: 28, zIndex: 2 }}>
            <SharedStoreBar
              storeName={store.name || "state"}
              keyValue={store.value || "active"}
              caption={store.caption || "live state"}
              accent={style.accent_primary}
            />
          </div>
        )}
      </div>
    </div>
  );
};

const DataStoryScene: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beats: VizoriseSceneProps["beats"];
}> = ({ style, payload, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bs = useBeatState(beats, frame);

  const showFitted = bs.isMounted("fitted_plot", 1);
  const showFormula = bs.isMounted("loss_formula", 1);
  const showBars = bs.isMounted("error_bars", 2);

  const b1Start = bs.mountFrame("fitted_plot", 1);
  const b2Start = bs.mountFrame("error_bars", 2);

  const pointReveal = safeInterpolate(frame, 0, 32, 0, 1);
  const baseLineDraw = safeInterpolate(frame, 16, 48, 0, 1);
  const morphProgress = showFitted
    ? spring({ frame: Math.max(0, frame - b1Start), fps, config: { damping: 18, stiffness: 70 } })
    : 0;
  const barsGrow = showBars
    ? spring({ frame: Math.max(0, frame - b2Start), fps, config: { damping: 18, stiffness: 65 } })
    : 0;

  const points = payload.points || [
    { x: 0.7, y: 9 }, { x: 1.1, y: 12 }, { x: 1.5, y: 18 }, { x: 2.2, y: 27 },
    { x: 3.8, y: 40 }, { x: 5.2, y: 38 }, { x: 6.1, y: 45 }, { x: 7.1, y: 51 },
    { x: 8.0, y: 46 }, { x: 8.3, y: 53 },
  ];

  const baseline = payload.baseline_line || { m: 0, b: 30, label: "the flat guess", color: "#9ca3af" };
  const fittedTarget = payload.fitted_line || { m: 5.3, b: 8.5, label: "our line", color: "#60a5fa" };
  const liveFitted = {
    m: baseline.m + (fittedTarget.m - baseline.m) * morphProgress,
    b: baseline.b + (fittedTarget.b - baseline.b) * morphProgress,
    label: morphProgress > 0.6 ? fittedTarget.label : "fitting...",
    color: fittedTarget.color,
  };
  const liveLoss = Math.round(270 - (270 - 48) * morphProgress);
  const bars: number[] = payload.error_bars || [4, 12, 18, 25, 36, 64, 121, 169, 256, 441];

  return (
    <div style={{ width: 1824, height: 980, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: 18, paddingLeft: 8 }}>
        <span style={{ fontFamily: style.font_serif || "Georgia, serif", fontSize: 48, fontWeight: 700, color: style.text_primary }}>
          {payload.title || "Mean squared error"}
        </span>
        {payload.subtitle && (
          <span style={{ fontFamily: style.font_serif || "Georgia, serif", fontSize: 42, color: style.text_muted }}>
            · {payload.subtitle}
          </span>
        )}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1.15fr", gap: 28, alignItems: "center", flex: 1 }}>
        {/* Left: Baseline Scatter */}
        <div style={{ display: "flex", justifyContent: "center" }}>
          <ScatterPlot
            points={points}
            xMax={payload.x_max || 10}
            yMax={payload.y_max || 70}
            xLabel={payload.x_label || "distance (km)"}
            yLabel={payload.y_label || "minutes"}
            line={baseline}
            callout={payload.baseline_callout || "loss 270"}
            pointRevealProgress={pointReveal}
            lineDrawProgress={baseLineDraw}
            width={490}
            height={680}
          />
        </div>

        {/* Center: Smoothly Rotating Line + Resizing Squared-Error Boxes */}
        <div style={{ display: "flex", justifyContent: "center" }}>
          <ScatterPlot
            points={points}
            xMax={payload.x_max || 10}
            yMax={payload.y_max || 70}
            xLabel={payload.x_label || "distance (km)"}
            yLabel={payload.y_label || "minutes"}
            line={liveFitted}
            showErrorSquares={true}
            squareOpacity={safeInterpolate(frame, 20, 48, 0.35, 0.95)}
            callout={showFitted ? `loss ${liveLoss}` : "loss 270"}
            pointRevealProgress={pointReveal}
            lineDrawProgress={baseLineDraw}
            width={490}
            height={680}
          />
        </div>

        {/* Right: Annotated KaTeX Formula + Growing Error Bars */}
        <div style={{ display: "flex", flexDirection: "column", gap: 24, alignItems: "center" }}>
          <div style={{ opacity: safeInterpolate(frame, 18, 45, 0.35, 1) }}>
            <AnnotatedFormula
              title={payload.formula_title || "Loss · mean squared error"}
              latex={payload.latex || String.raw`L(w, b) = \frac{1}{n}\sum (wx_i + b - y_i)^2`}
              annotations={payload.annotations || [
                { label: "average" },
                { label: "prediction", color: "#60a5fa" },
                { label: "actual", color: "#f59e0b" },
              ]}
              activeAnnotationIdx={bs.activeBeatIdx % 3}
              resultLine={showFormula ? `MSE = ${liveLoss}` : undefined}
              width={600}
              style={style}
            />
          </div>

          <div
            style={{
              padding: "20px 24px",
              borderRadius: 16,
              backgroundColor: "#222428",
              border: `1.5px solid ${style.border_color}`,
              opacity: safeInterpolate(frame, b2Start, b2Start + 20, 0.25, 1),
            }}
          >
            <BarSeries
              values={bars}
              threshold={payload.bar_threshold || 270}
              thresholdLabel={payload.bar_threshold_label || "average = 270"}
              caption={payload.bar_caption || "each order's squared error"}
              growProgress={Math.max(0.15, barsGrow)}
              width={550}
              height={220}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export const EditorialScene: React.FC<VizoriseSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const style = { ...DEFAULT_STYLE, ...(props.style || {}) };
  const beats = props.beats || [];
  const archetype = props.archetype || "token_matrix_sim";
  const payload = props.visual_payload || {};

  const b1 = beats[1] || { start_frame: Math.floor(props.duration_frames * 0.4) };
  const zoomedIn = frame >= b1.start_frame;

  const keyframes =
    archetype === "token_matrix_sim"
      ? [
          { frame: 0, scale: 1.0, translateX: 0, translateY: 0 },
          { frame: b1.start_frame, scale: 1.06, translateX: 0, translateY: -8 },
        ]
      : [
          { frame: 0, scale: 0.98, translateX: 0, translateY: 0 },
          { frame: b1.start_frame, scale: 1.0, translateX: 0, translateY: 0 },
        ];

  const renderArchetype = () => {
    switch (archetype) {
      case "data_story":
        return <DataStoryScene style={style} payload={{ title: props.title, ...payload }} beats={beats} />;
      case "animated_flowchart":
        return <AnimatedFlowchart style={style} payload={{ title: props.title, ...payload }} beats={beats} />;
      case "formula_substitution":
        return <FormulaSubstitution style={style} payload={{ title: props.title, ...payload }} beats={beats} />;
      case "comparison_split":
        return <ComparisonSplit style={style} payload={payload} beats={beats} />;
      case "editorial_quote":
        return <EditorialQuote style={style} payload={payload} />;
      case "token_matrix_sim":
      default: {
        const showHook = frame < Math.min(65, Math.floor((beats[0]?.end_frame ?? 120) * 0.45));
        return showHook ? (
          <KineticHeadline
            text={payload.headline || "One new token shouldn't cost a thousand recomputations."}
            highlightWord={payload.highlight_word || "thousand"}
            style={style}
          />
        ) : (
          <TokenMatrixSim
            style={style}
            payload={payload}
            beatStartFrame={Math.min(65, Math.floor((beats[0]?.end_frame ?? 120) * 0.45))}
            zoomedIn={zoomedIn}
          />
        );
      }
    }
  };

  return (
    <EditorialBackdrop
      title={props.title}
      badge={archetype.replace(/_/g, " ")}
      progress={frame / Math.max(1, props.duration_frames)}
      footerLeft={props.visual_metaphor}
      footerRight={`beat ${Math.min(beats.length, beats.findIndex((b) => frame >= b.start_frame && frame <= b.end_frame) + 1 || 1)} / ${Math.max(1, beats.length)}`}
      style={style}
    >
      <CameraViewport keyframes={keyframes}>{renderArchetype()}</CameraViewport>
    </EditorialBackdrop>
  );
};

import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { CameraViewport } from "../components/CameraViewport";
import { DEFAULT_STYLE, VizoriseSceneProps } from "../design/tokens";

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
        fontFamily: style.font_sans,
        fontSize: 82,
        fontWeight: 700,
        letterSpacing: "-0.03em",
        color: style.text_primary,
        opacity: interpolate(enter, [0, 1], [0, 1]),
        transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px)`,
        textAlign: "center",
        maxWidth: 1520,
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
  const tokens = ["The", "cat", "sat", "on", "the", "mat", "because", "it"];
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
          {payload.subtitle || "Autoregressive Decoding · Without KV Cache"}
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
          {zoomedIn ? "O(N²) redundant K/V projections" : `token ${activeStep} / ${tokens.length}`}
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
  const b1 = beats[1]?.start_frame ?? 90;
  const b2 = beats[2]?.start_frame ?? 180;

  const numReveal = spring({ frame: Math.max(0, frame - b1), fps, config: { damping: 18 } });
  const tagsReveal = spring({ frame: Math.max(0, frame - b2), fps, config: { damping: 18 } });

  const tags: string[] = payload.tags || [
    "INT8 / FP8 Quantization",
    "Sliding Window Attention",
    "PagedAttention (vLLM)",
  ];

  return (
    <div style={{ width: 1560, display: "flex", flexDirection: "column", gap: 40 }}>
      <div
        style={{
          fontFamily: style.font_mono,
          fontSize: 28,
          color: style.text_muted,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
        }}
      >
        {payload.subtitle || "Memory Tradeoff · 7B Model (FP16)"}
      </div>

      {/* Symbolic equation card */}
      <div
        style={{
          padding: "44px 56px",
          borderRadius: 16,
          backgroundColor: style.surface_color,
          border: `1px solid ${style.border_color}`,
          display: "flex",
          flexDirection: "column",
          gap: 28,
        }}
      >
        <div style={{ fontFamily: style.font_mono, fontSize: 44, color: style.text_primary }}>
          {payload.formula_sym || "KV Memory = 2 × L × H_kv × d_h × seq_len × bytes"}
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
            fontSize: 48,
            fontWeight: 700,
            color: style.accent_primary,
            opacity: frame >= b1 ? interpolate(numReveal, [0, 1], [0, 1]) : 0.15,
            transform: `translateY(${frame >= b1 ? interpolate(numReveal, [0, 1], [16, 0]) : 0}px)`,
          }}
        >
          {payload.formula_num || "2 × 32 × 32 × 128 × 4096 × 2B ≈ 2.1 GB (1.3 GB w/ GQA)"}
        </div>
      </div>

      {/* Optimization technique pills */}
      <div
        style={{
          display: "flex",
          gap: 24,
          opacity: frame >= b2 ? interpolate(tagsReveal, [0, 1], [0, 1]) : 0.15,
          transform: `translateY(${frame >= b2 ? interpolate(tagsReveal, [0, 1], [18, 0]) : 0}px)`,
        }}
      >
        {tags.map((t, i) => (
          <div
            key={i}
            style={{
              flex: 1,
              padding: "28px 32px",
              borderRadius: 14,
              backgroundColor: style.surface_color,
              border: `1px solid ${i === 2 ? style.accent_primary : style.border_color}`,
              fontFamily: style.font_sans,
              fontSize: 30,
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
  );
};

const ComparisonSplit: React.FC<{
  style: VizoriseSceneProps["style"];
  payload: Record<string, any>;
  beats: VizoriseSceneProps["beats"];
}> = ({ style, payload, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const b1 = beats[1]?.start_frame ?? 80;
  const b2 = beats[2]?.start_frame ?? 160;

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
          <div style={{ fontSize: 56, fontWeight: 700, color: style.text_primary }}>{left.title}</div>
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
          <div style={{ fontSize: 56, fontWeight: 700, color: style.accent_primary }}>{right.title}</div>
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
      <div style={{ fontSize: 44, lineHeight: 1.4, color: style.text_primary, fontWeight: 500 }}>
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
      case "formula_substitution":
        return <FormulaSubstitution style={style} payload={payload} beats={beats} />;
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
          top: 44,
          left: 72,
          fontSize: 28,
          fontWeight: 600,
          color: style.text_muted,
          letterSpacing: "0.01em",
        }}
      >
        {props.title}
      </div>

      <CameraViewport keyframes={keyframes}>{renderArchetype()}</CameraViewport>
    </AbsoluteFill>
  );
};

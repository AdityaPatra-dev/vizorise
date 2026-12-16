import React from "react";
import katex from "katex";
import "katex/dist/katex.min.css";
import { spring, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { getLength, getPointAtLength } from "@remotion/paths";
import { DEFAULT_STYLE, VideoStyleTokens, safeInterpolate } from "../design/tokens";

export const EditorialBackdrop: React.FC<{
  title?: string;
  badge?: string;
  footerLeft?: string;
  footerRight?: string;
  progress?: number;
  style?: VideoStyleTokens;
  children: React.ReactNode;
}> = ({
  title,
  badge,
  progress,
  style = DEFAULT_STYLE,
  children,
}) => {
  const clampedProgress =
    typeof progress === "number" ? Math.min(1, Math.max(0, progress)) : null;

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        background: `radial-gradient(ellipse at 50% 44%, #252525 0%, ${style.bg_color} 64%, #141414 100%)`,
        fontFamily: style.font_sans,
        color: style.text_primary,
        overflow: "hidden",
        display: "flex",
        flexDirection: "column",
        padding: "28px 56px 32px",
        boxSizing: "border-box",
      }}
    >
      {/* Subtle architectural dot-grid */}
      <svg
        width="100%"
        height="100%"
        style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity: 0.2 }}
      >
        <defs>
          <pattern id="vizorise-dot-grid" width="36" height="36" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="1.2" fill="#4b5563" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#vizorise-dot-grid)" />
      </svg>

      {/* Clean editorial header + progress bar */}
      {(title || badge || clampedProgress !== null) && (
        <div
          style={{
            position: "relative",
            zIndex: 3,
            display: "flex",
            flexDirection: "column",
            gap: 10,
            marginBottom: 12,
            flexShrink: 0,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
            <div
              style={{
                fontFamily: style.font_serif || style.font_sans,
                fontSize: 32,
                fontWeight: 700,
                color: style.text_primary,
                letterSpacing: "-0.01em",
              }}
            >
              {title || ""}
            </div>
            {badge && (
              <div
                style={{
                  fontFamily: style.font_mono,
                  fontSize: 18,
                  color: style.accent_primary,
                  border: `1px solid ${style.border_color}`,
                  backgroundColor: style.surface_color,
                  borderRadius: 999,
                  padding: "6px 16px",
                }}
              >
                {badge}
              </div>
            )}
          </div>
          {clampedProgress !== null && (
            <div style={{ width: "100%", height: 3, backgroundColor: "#2d3036", borderRadius: 2, overflow: "hidden" }}>
              <div
                style={{
                  width: `${Math.round(clampedProgress * 1000) / 10}%`,
                  height: "100%",
                  backgroundColor: style.accent_primary,
                }}
              />
            </div>
          )}
        </div>
      )}

      {/* Full-bleed main stage */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          flex: 1,
          width: "100%",
          minHeight: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {children}
      </div>
    </div>
  );
};

export const HatchedBar: React.FC<{
  label: string;
  valueLabel: string;
  subCaption?: string;
  fillRatio: number; // 0..1
  color?: string;
  maxWidth?: number;
}> = ({ label, valueLabel, subCaption, fillRatio, color = "#22c55e", maxWidth = 340 }) => {
  const clamped = Math.min(1, Math.max(0.05, fillRatio));
  const barWidth = Math.round(maxWidth * clamped);
  const patId = `hatch-${label.replace(/[^a-zA-Z0-9]/g, "")}`;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
        <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 25, fontWeight: 600, color: "#f3f4f6" }}>
          {label}
        </span>
        <span style={{ fontFamily: DEFAULT_STYLE.font_mono, fontSize: 24, fontWeight: 700, color }}>
          {valueLabel}
        </span>
      </div>
      <svg width={maxWidth} height="28" viewBox={`0 0 ${maxWidth} 28`} fill="none">
        <defs>
          <pattern id={patId} width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
            <rect width="10" height="10" fill={color} fillOpacity="0.22" />
            <line x1="0" y1="0" x2="0" y2="10" stroke={color} strokeWidth="3.5" strokeOpacity="0.85" />
          </pattern>
        </defs>
        <rect x="0" y="2" width={maxWidth} height="24" rx="5" fill="#181818" stroke="#3a3a3a" strokeWidth="1.5" />
        <rect x="0" y="2" width={barWidth} height="24" rx="5" fill={`url(#${patId})`} stroke={color} strokeWidth="2" />
      </svg>
      {subCaption && (
        <span style={{ fontFamily: DEFAULT_STYLE.font_mono, fontSize: 15, color: "#9ca3af" }}>{subCaption}</span>
      )}
    </div>
  );
};

export const UnitGrid: React.FC<{
  total: number;
  active: number;
  columns?: number;
  color?: string;
  shape?: "square" | "circle";
  size?: number;
}> = ({ total, active, columns = 12, color = "#38bdf8", shape = "square", size = 18 }) => {
  const items = Array.from({ length: total });
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: `repeat(${columns}, ${size}px)`,
        gap: 6,
      }}
    >
      {items.map((_, idx) => {
        const isOn = idx < active;
        return (
          <div
            key={idx}
            style={{
              width: size,
              height: size,
              borderRadius: shape === "circle" ? 99 : 4,
              backgroundColor: isOn ? color : "rgba(255,255,255,0.05)",
              border: `1.5px solid ${isOn ? color : "#3a3a3a"}`,
            }}
          />
        );
      })}
    </div>
  );
};

export const LegendPill: React.FC<{
  label: string;
  color?: string;
  active?: boolean;
}> = ({ label, color = "#9ca3af", active = false }) => (
  <div
    style={{
      padding: "10px 18px",
      borderRadius: 10,
      border: `1.5px dashed ${active ? color : "#4b5563"}`,
      backgroundColor: active ? "rgba(245, 158, 11, 0.1)" : "rgba(255,255,255,0.03)",
      fontFamily: DEFAULT_STYLE.font_mono,
      fontSize: 18,
      fontWeight: 600,
      color: active ? color : "#d1d5db",
      letterSpacing: "0.06em",
      textTransform: "uppercase",
      display: "inline-flex",
      alignItems: "center",
      gap: 10,
    }}
  >
    <span style={{ width: 9, height: 9, borderRadius: 99, backgroundColor: color, display: "inline-block" }} />
    {label}
  </div>
);

export const FlowConnector: React.FC<{
  label?: string;
  color?: string;
  direction?: "right" | "down";
  width?: number;
}> = ({ label, color = "#f59e0b", direction = "right", width = 110 }) => {
  if (direction === "down") {
    return (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
        <svg width="36" height="54" viewBox="0 0 36 54" fill="none">
          <line x1="18" y1="2" x2="18" y2="42" stroke={color} strokeWidth="2.5" strokeDasharray="6 4" />
          <polygon points="10,36 26,36 18,50" fill={color} />
        </svg>
        {label && (
          <span style={{ fontFamily: DEFAULT_STYLE.font_mono, fontSize: 15, color }}>{label}</span>
        )}
      </div>
    );
  }
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
      {label && (
        <span
          style={{
            fontFamily: DEFAULT_STYLE.font_mono,
            fontSize: 16,
            color,
            backgroundColor: "#1a1a1a",
            border: `1px solid ${color}`,
            padding: "3px 10px",
            borderRadius: 6,
          }}
        >
          {label}
        </span>
      )}
      <svg width={width} height="28" viewBox={`0 0 ${width} 28`} fill="none">
        <line x1="4" y1="14" x2={width - 16} y2="14" stroke={color} strokeWidth="3" strokeDasharray="7 5" />
        <polygon points={`${width - 18},6 ${width - 18},22 ${width - 2},14`} fill={color} />
      </svg>
    </div>
  );
};

export const ArchitecturalStack: React.FC<{
  frameLabel?: string;
  accent?: string;
  children: React.ReactNode;
}> = ({ frameLabel, accent = "#f59e0b", children }) => (
  <div
    style={{
      position: "relative",
      width: "100%",
      padding: "28px 26px 22px 26px",
      borderRadius: 18,
      border: `2px dashed ${accent}`,
      backgroundColor: "rgba(24, 24, 24, 0.72)",
      display: "flex",
      flexDirection: "column",
      gap: 14,
      boxSizing: "border-box",
    }}
  >
    {frameLabel && (
      <span
        style={{
          position: "absolute",
          top: -14,
          left: 24,
          backgroundColor: "#1e1e1e",
          padding: "2px 12px",
          fontFamily: DEFAULT_STYLE.font_mono,
          fontSize: 16,
          color: accent,
          border: `1px solid ${accent}`,
          borderRadius: 6,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
        }}
      >
        {frameLabel}
      </span>
    )}
    {children}
  </div>
);

export const LayerCard: React.FC<{
  title: string;
  unitPill?: string;
  active?: boolean;
  accent?: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}> = ({ title, unitPill, active = false, accent = "#f59e0b", icon, children }) => (
  <div
    style={{
      display: "grid",
      gridTemplateColumns: unitPill ? "230px 1fr 190px" : "230px 1fr",
      alignItems: "center",
      gap: 20,
      padding: "16px 22px",
      borderRadius: 12,
      backgroundColor: active ? "rgba(245, 158, 11, 0.08)" : "#232323",
      border: `1.5px solid ${active ? accent : "#3a3a3a"}`,
    }}
  >
    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
      {icon}
      <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 27, fontWeight: 600, color: active ? accent : "#f3f4f6" }}>
        {title}
      </span>
    </div>
    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>{children}</div>
    {unitPill && (
      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <LegendPill label={unitPill} color={active ? accent : "#38bdf8"} active={active} />
      </div>
    )}
  </div>
);

export const EditorialSpreadLayout: React.FC<{
  left?: React.ReactNode;
  center?: React.ReactNode;
  right?: React.ReactNode;
  children?: React.ReactNode;
  leftTitle?: string;
  centerTitle?: string;
  rightTitle?: string;
  showConnectors?: boolean;
  connectorLeftLabel?: string;
  connectorRightLabel?: string;
  bordered?: boolean;
  style?: any;
}> = ({
  left,
  center,
  right,
  children,
  leftTitle,
  centerTitle,
  rightTitle,
  showConnectors = false,
  connectorLeftLabel,
  connectorRightLabel,
  bordered = false,
  style = DEFAULT_STYLE,
}) => {
  const cols =
    left && right
      ? showConnectors
        ? "1fr auto 1.35fr auto 1fr"
        : "1fr 1.35fr 1fr"
      : left || right
        ? showConnectors
          ? "1fr auto 1.3fr"
          : "1fr 1.3fr"
        : "1fr";

  const panelStyle: React.CSSProperties = {
    backgroundColor: bordered ? "rgba(38, 38, 38, 0.55)" : "transparent",
    border: bordered ? `1px solid ${style.border_color}` : "none",
    borderRadius: bordered ? 18 : 0,
    padding: bordered ? "24px 26px" : "12px 14px",
    height: "100%",
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
    alignItems: "center",
    gap: 20,
    boxSizing: "border-box",
  };

  const titleStyle: React.CSSProperties = {
    alignSelf: "flex-start",
    fontFamily: style.font_mono,
    fontSize: 16,
    color: style.text_muted,
    textTransform: "uppercase",
    letterSpacing: "0.08em",
  };

  return (
    <div
      style={{
        width: 1824,
        height: 980,
        display: "grid",
        gridTemplateColumns: cols,
        gap: showConnectors ? 18 : 28,
        alignItems: "center",
        fontFamily: style.font_sans,
      }}
    >
      {left && (
        <div style={panelStyle}>
          {leftTitle && <div style={titleStyle}>{leftTitle}</div>}
          {left}
        </div>
      )}
      {left && showConnectors && <FlowConnector label={connectorLeftLabel} />}
      <div style={{ ...panelStyle, borderColor: "rgba(245, 158, 11, 0.35)" }}>
        {centerTitle && <div style={titleStyle}>{centerTitle}</div>}
        {center ?? children}
      </div>
      {right && showConnectors && <FlowConnector label={connectorRightLabel} />}
      {right && (
        <div style={panelStyle}>
          {rightTitle && <div style={titleStyle}>{rightTitle}</div>}
          {right}
        </div>
      )}
    </div>
  );
};

export const PersonAtDesk: React.FC<{
  pose?: "typing" | "shrug";
  label?: string;
  accent?: string;
}> = ({ pose = "typing", label = "Developer", accent = "#38bdf8" }) => {
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
      <svg width="310" height="290" viewBox="0 0 260 250" fill="none">
        <rect x="28" y="172" width="204" height="10" rx="3" fill="#262626" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="48" y1="182" x2="48" y2="232" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="212" y1="182" x2="212" y2="232" stroke="#9ca3af" strokeWidth="2.5" />
        <path d="M150 172 L188 172 L202 126 L166 126 Z" fill="#262626" stroke="#f3f4f6" strokeWidth="2.5" />
        <line x1="138" y1="172" x2="190" y2="172" stroke="#f3f4f6" strokeWidth="3" />
        <rect x="46" y="198" width="52" height="8" rx="3" fill="#262626" stroke="#9ca3af" strokeWidth="2" />
        <line x1="60" y1="206" x2="54" y2="234" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="84" y1="206" x2="90" y2="234" stroke="#9ca3af" strokeWidth="2.5" />
        <path d="M62 172 C62 132, 108 132, 108 172 Z" fill={accent} stroke="#f3f4f6" strokeWidth="2.5" />
        {pose === "typing" ? (
          <path d="M92 146 L142 164" stroke="#e5c19c" strokeWidth="8" strokeLinecap="round" />
        ) : (
          <>
            <path d="M68 148 L36 124 L42 106" stroke="#e5c19c" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M104 148 L136 124 L130 106" stroke="#e5c19c" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          </>
        )}
        <circle cx="86" cy="98" r="28" fill="#e5c19c" stroke="#f3f4f6" strokeWidth="2.5" />
        <circle cx="76" cy="94" r="2.5" fill="#1e1e1e" />
        <circle cx="96" cy="94" r="2.5" fill="#1e1e1e" />
        <path d="M77 108 Q86 112 95 108" stroke="#1e1e1e" strokeWidth="2.5" strokeLinecap="round" />
      </svg>
      <span style={{ fontSize: 22, color: "#9ca3af", fontFamily: DEFAULT_STYLE.font_mono }}>{label}</span>
    </div>
  );
};

export const DeviceMockup: React.FC<{
  appTitle: string;
  promptText: string;
  streamingText: string;
  progress: number;
  style?: VideoStyleTokens;
}> = ({ appTitle, promptText, streamingText, progress, style = DEFAULT_STYLE }) => {
  const words = streamingText.split(" ");
  const visibleCount = Math.max(1, Math.floor(words.length * Math.min(1, Math.max(0, progress))));
  const shown = words.slice(0, visibleCount).join(" ");

  return (
    <div
      style={{
        width: 440,
        minHeight: 500,
        borderRadius: 28,
        border: `2px solid ${style.text_muted}`,
        backgroundColor: "#161616",
        padding: "26px 28px",
        display: "flex",
        flexDirection: "column",
        gap: 18,
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 600, color: style.text_primary, textAlign: "center", borderBottom: `1px solid ${style.border_color}`, paddingBottom: 12 }}>
        {appTitle}
      </div>
      <div style={{ fontSize: 16, color: style.text_muted, fontFamily: style.font_mono }}>input</div>
      <div style={{ padding: "14px 18px", borderRadius: 10, backgroundColor: style.surface_color, border: `1px solid ${style.border_color}`, fontSize: 22, color: style.text_primary }}>
        {promptText}
      </div>
      <div style={{ fontSize: 16, color: style.text_muted, fontFamily: style.font_mono }}>output</div>
      <div style={{ fontSize: 23, color: style.text_primary, lineHeight: 1.48 }}>
        {shown}
        <span style={{ color: style.accent_primary }}>▌</span>
      </div>
    </div>
  );
};

export const ServerRack: React.FC<{
  powered?: boolean;
  label?: string;
  load?: number;
}> = ({ powered = true, label = "GPU Cluster", load = 0.75 }) => {
  const activeLeds = Math.round(4 * Math.min(1, Math.max(0, load)));
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
      <svg width="260" height="250" viewBox="0 0 240 240" fill="none">
        <rect x="40" y="24" width="120" height="190" rx="10" fill="#262626" stroke={powered ? "#f3f4f6" : "#ef4444"} strokeWidth="2.5" />
        {[0, 1, 2, 3].map((row) => (
          <g key={row}>
            <rect x="54" y={40 + row * 42} width="92" height="28" rx="4" fill="#1e1e1e" stroke="#3a3a3a" strokeWidth="1.5" />
            <circle cx="68" cy={54 + row * 42} r="4" fill={powered && row < activeLeds ? "#22c55e" : "#4b5563"} />
            <line x1="82" y1={54 + row * 42} x2="132" y2={54 + row * 42} stroke="#4b5563" strokeWidth="2.5" />
          </g>
        ))}
        <path d="M160 150 C190 150, 190 185, 206 185" stroke={powered ? "#22c55e" : "#ef4444"} strokeWidth="3" strokeDasharray={powered ? "none" : "5 4"} />
        <rect x="206" y="174" width="18" height="22" rx="3" fill="#262626" stroke={powered ? "#22c55e" : "#ef4444"} strokeWidth="2" />
      </svg>
      <span style={{ fontSize: 20, fontFamily: DEFAULT_STYLE.font_mono, color: powered ? "#22c55e" : "#ef4444" }}>
        {label} {powered ? "● online" : "✕ no power"}
      </span>
    </div>
  );
};

export const BalanceScale: React.FC<{
  leftLabel: string;
  leftValue: string;
  rightLabel: string;
  rightValue: string;
  tilt?: number;
}> = ({ leftLabel, leftValue, rightLabel, rightValue, tilt = -0.35 }) => {
  const angle = Math.max(-18, Math.min(18, tilt * 18));
  return (
    <svg width="460" height="260" viewBox="0 0 460 260" fill="none">
      <rect x="170" y="220" width="120" height="12" rx="4" fill="#3a3a3a" />
      <line x1="230" y1="60" x2="230" y2="220" stroke="#9ca3af" strokeWidth="4" />
      <polygon points="230,44 218,64 242,64" fill="#f59e0b" />
      <g transform={`rotate(${angle}, 230, 66)`}>
        <line x1="80" y1="66" x2="380" y2="66" stroke="#f3f4f6" strokeWidth="4" strokeLinecap="round" />
        <line x1="95" y1="66" x2="70" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <line x1="95" y1="66" x2="120" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <rect x="52" y="114" width="86" height="26" rx="4" fill="#38bdf8" fillOpacity="0.85" />
        <text x="95" y="168" textAnchor="middle" fill="#f3f4f6" fontSize="20" fontFamily="monospace">{leftValue}</text>
        <text x="95" y="192" textAnchor="middle" fill="#9ca3af" fontSize="16">{leftLabel}</text>
        <line x1="365" y1="66" x2="340" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <line x1="365" y1="66" x2="390" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <rect x="328" y="128" width="74" height="12" rx="3" fill="#f59e0b" fillOpacity="0.85" />
        <text x="365" y="168" textAnchor="middle" fill="#f59e0b" fontSize="20" fontFamily="monospace">{rightValue}</text>
        <text x="365" y="192" textAnchor="middle" fill="#9ca3af" fontSize="16">{rightLabel}</text>
      </g>
    </svg>
  );
};

export const GaugeMeter: React.FC<{
  value: number;
  readout: string;
  maxLabel?: string;
  subtitle?: string;
}> = ({ value, readout, maxLabel = "100%", subtitle = "rate" }) => {
  const clamped = Math.min(1, Math.max(0, value));
  const angleDeg = -90 + clamped * 180;
  return (
    <svg width="340" height="220" viewBox="0 0 340 220" fill="none">
      <path d="M 40 165 A 130 130 0 0 1 300 165" stroke="#3a3a3a" strokeWidth="14" strokeLinecap="round" />
      <path
        d="M 40 165 A 130 130 0 0 1 300 165"
        stroke="#f59e0b"
        strokeWidth="14"
        strokeLinecap="round"
        strokeDasharray="408"
        strokeDashoffset={408 * (1 - clamped)}
      />
      <g transform={`rotate(${angleDeg}, 170, 165)`}>
        <line x1="170" y1="165" x2="170" y2="55" stroke="#f3f4f6" strokeWidth="4" strokeLinecap="round" />
      </g>
      <circle cx="170" cy="165" r="9" fill="#f59e0b" />
      <text x="170" y="200" textAnchor="middle" fill="#f59e0b" fontSize="28" fontWeight="700" fontFamily="monospace">
        {readout}
      </text>
      <text x="30" y="192" fill="#9ca3af" fontSize="16" fontFamily="monospace">0</text>
      <text x="285" y="192" fill="#9ca3af" fontSize="16" fontFamily="monospace">{maxLabel}</text>
      <text x="170" y="218" textAnchor="middle" fill="#9ca3af" fontSize="16">{subtitle}</text>
    </svg>
  );
};

export interface CodeLineItem {
  num: number | string;
  text?: string;
  code?: string;
  highlight?: boolean;
  diff?: "add" | "remove" | null;
  dim?: boolean;
}

export const CodeWindow: React.FC<{
  filename?: string;
  lines: CodeLineItem[];
  activeLine?: number;
  width?: number;
  style?: any;
}> = ({ filename = "server · pseudocode", lines, activeLine, width = 540, style = DEFAULT_STYLE }) => (
  <div
    style={{
      width,
      borderRadius: 14,
      backgroundColor: "#16181d",
      border: `1.5px solid ${style.border_color}`,
      overflow: "hidden",
      boxShadow: "0 18px 40px rgba(0,0,0,0.45)",
      fontFamily: style.font_mono,
    }}
  >
    {/* Window titlebar */}
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 8,
        padding: "12px 16px",
        backgroundColor: "#1f2229",
        borderBottom: `1px solid ${style.border_color}`,
      }}
    >
      <span style={{ width: 11, height: 11, borderRadius: 99, backgroundColor: "#4b5563" }} />
      <span style={{ width: 11, height: 11, borderRadius: 99, backgroundColor: "#4b5563" }} />
      <span style={{ width: 11, height: 11, borderRadius: 99, backgroundColor: "#4b5563" }} />
      <span
        style={{
          marginLeft: 14,
          padding: "4px 14px",
          borderRadius: 8,
          backgroundColor: "#262932",
          borderTop: `2px solid ${style.accent_primary}`,
          fontSize: 16,
          color: style.text_primary,
        }}
      >
        {filename}
      </span>
    </div>

    {/* Code lines */}
    <div style={{ padding: "14px 0", display: "flex", flexDirection: "column", gap: 3 }}>
      {lines.map((line, i) => {
        const isActive = activeLine !== undefined && Number(line.num) === activeLine;
        const isAdd = line.diff === "add";
        return (
          <div
            key={i}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 14,
              padding: "4px 18px",
              backgroundColor: isActive
                ? "rgba(245, 158, 11, 0.16)"
                : isAdd
                  ? "rgba(34, 197, 94, 0.12)"
                  : "transparent",
              borderLeft: isActive
                ? `3px solid ${style.accent_primary}`
                : isAdd
                  ? "3px solid #22c55e"
                  : "3px solid transparent",
              opacity: line.dim ? 0.45 : 1,
            }}
          >
            <span style={{ width: 26, textAlign: "right", fontSize: 15, color: "#6b7280", userSelect: "none" }}>
              {isAdd ? "+" : line.num}
            </span>
            <span
              style={{
                fontSize: 17,
                color: isActive ? style.accent_primary : isAdd ? "#86efac" : style.text_primary,
                whiteSpace: "pre",
              }}
            >
              {line.text ?? line.code ?? ""}
            </span>
          </div>
        );
      })}
    </div>
  </div>
);

export const DataTableCard: React.FC<{
  badge: string;
  headers: string[];
  rows: { cells: string[]; active?: boolean; dim?: boolean }[];
  accent?: string;
  width?: number;
  style?: any;
}> = ({ badge, headers, rows, accent = "#2dd4bf", width = 440, style = DEFAULT_STYLE }) => (
  <div style={{ position: "relative", width, paddingTop: 14 }}>
    <span
      style={{
        position: "absolute",
        top: 0,
        left: 16,
        backgroundColor: "#1a2424",
        border: `1px solid ${accent}`,
        color: accent,
        fontFamily: style.font_mono,
        fontSize: 15,
        padding: "2px 12px",
        borderRadius: 6,
      }}
    >
      {badge}
    </span>
    <div
      style={{
        borderRadius: 12,
        border: `1.5px solid ${accent}`,
        backgroundColor: "rgba(20, 28, 30, 0.85)",
        padding: "20px 18px 14px 18px",
        fontFamily: style.font_mono,
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: `repeat(${headers.length}, 1fr)`,
          borderBottom: `1px solid rgba(45, 212, 191, 0.35)`,
          paddingBottom: 8,
          marginBottom: 8,
          fontSize: 15,
          color: accent,
        }}
      >
        {headers.map((h, i) => (
          <span key={i}>{h}</span>
        ))}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {rows.map((r, rIdx) => (
          <div
            key={rIdx}
            style={{
              display: "grid",
              gridTemplateColumns: `repeat(${headers.length}, 1fr)`,
              fontSize: 16,
              color: r.active ? style.accent_primary : style.text_primary,
              opacity: r.dim ? 0.38 : 1,
              fontWeight: r.active ? 700 : 400,
            }}
          >
            {r.cells.map((c, cIdx) => (
              <span key={cIdx}>{c}</span>
            ))}
          </div>
        ))}
      </div>
    </div>
  </div>
);

export const DatabaseCylinder: React.FC<{
  label?: string;
  cpuPercent?: number;
  width?: number;
}> = ({ label = "database", cpuPercent = 45 }) => {
  const barColor = cpuPercent >= 85 ? "#ef4444" : cpuPercent >= 65 ? "#f59e0b" : "#22c55e";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
        <svg width="118" height="132" viewBox="0 0 118 132" fill="none">
          <path d="M14 26 L14 104 C14 116 104 116 104 104 L104 26" fill="#23262d" stroke="#fca5a5" strokeWidth="2.5" />
          <ellipse cx="59" cy="26" rx="45" ry="13" fill="#2d3139" stroke="#fca5a5" strokeWidth="2.5" />
          <line x1="34" y1="54" x2="72" y2="54" stroke="#2dd4bf" strokeWidth="3.5" strokeLinecap="round" />
          <line x1="34" y1="74" x2="84" y2="74" stroke="#2dd4bf" strokeWidth="3.5" strokeLinecap="round" />
          <line x1="34" y1="94" x2="64" y2="94" stroke="#2dd4bf" strokeWidth="3.5" strokeLinecap="round" />
        </svg>
        <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 20, color: "#f3f4f6" }}>{label}</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6, width: 112 }}>
        <span style={{ fontFamily: DEFAULT_STYLE.font_mono, fontSize: 18, color: cpuPercent >= 85 ? "#fca5a5" : "#f3f4f6" }}>
          CPU {Math.round(cpuPercent)}%
        </span>
        <div style={{ width: "100%", height: 8, borderRadius: 99, backgroundColor: "#2d2d2d", overflow: "hidden" }}>
          <div style={{ width: `${Math.min(100, Math.max(4, cpuPercent))}%`, height: "100%", backgroundColor: barColor }} />
        </div>
      </div>
    </div>
  );
};

export const LoadBalancerNode: React.FC<{ label?: string; active?: boolean }> = ({
  label = "load balancer",
  active = true,
}) => (
  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
    <svg width="78" height="78" viewBox="0 0 78 78" fill="none">
      <polygon
        points="39,5 69,22 69,56 39,73 9,56 9,22"
        fill="#1e222a"
        stroke={active ? "#a855f7" : "#4b5563"}
        strokeWidth="2.5"
      />
      <path d="M22 39 L48 39 M40 28 L52 39 L40 50" stroke="#38bdf8" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="54" cy="25" r="3" fill="#f59e0b" />
      <circle cx="54" cy="53" r="3" fill="#22c55e" />
    </svg>
    <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 17, color: "#d1d5db" }}>{label}</span>
  </div>
);

export const RingGauge: React.FC<{
  value: number; // 0..1
  readout: string;
  label: string;
  previousReadout?: string;
  color?: string;
}> = ({ value, readout, label, previousReadout, color = "#f59e0b" }) => {
  const r = 34;
  const circ = 2 * Math.PI * r;
  const clamped = Math.min(1, Math.max(0.05, value));
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
      {previousReadout && (
        <span
          style={{
            fontFamily: DEFAULT_STYLE.font_mono,
            fontSize: 17,
            color: "#9ca3af",
            textDecoration: "line-through",
          }}
        >
          {previousReadout}
        </span>
      )}
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
        <svg width="88" height="88" viewBox="0 0 88 88">
          <circle cx="44" cy="44" r={r} fill="#18181b" stroke="#3a3a3a" strokeWidth="7" />
          <circle
            cx="44"
            cy="44"
            r={r}
            fill="none"
            stroke={color}
            strokeWidth="7"
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={circ * (1 - clamped)}
            transform="rotate(-90 44 44)"
          />
          <text
            x="44"
            y="49"
            textAnchor="middle"
            fill={color}
            fontSize="16"
            fontWeight="700"
            fontFamily={DEFAULT_STYLE.font_mono}
          >
            {readout}
          </text>
        </svg>
        <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 18, color }}>{label}</span>
      </div>
    </div>
  );
};

export const AnimatedWire: React.FC<{
  d: string;
  color?: string;
  frame: number;
  packetLabel?: string;
  packetColor?: string;
  packetStartFrame?: number;
  packetEndFrame?: number;
  repeatFrames?: number;
  dashed?: boolean;
}> = ({
  d,
  color = "#38bdf8",
  frame,
  packetLabel,
  packetColor = "#f59e0b",
  packetStartFrame = 0,
  packetEndFrame = 60,
  repeatFrames,
  dashed = false,
}) => {
  const totalLen = React.useMemo(() => getLength(d), [d]);
  const span = Math.max(10, packetEndFrame - packetStartFrame);
  const localFrame =
    repeatFrames && repeatFrames > 0 && frame >= packetStartFrame
      ? packetStartFrame + ((frame - packetStartFrame) % repeatFrames)
      : frame;
  const effectiveEnd = repeatFrames && repeatFrames > 0 ? packetStartFrame + Math.min(span, repeatFrames - 4) : packetEndFrame;
  const t = safeInterpolate(localFrame, packetStartFrame, effectiveEnd, 0, 1);
  const pt = React.useMemo(
    () => getPointAtLength(d, Math.max(0, Math.min(totalLen, t * totalLen))),
    [d, t, totalLen]
  );
  const showPacket =
    Boolean(pt) &&
    frame >= packetStartFrame &&
    (repeatFrames && repeatFrames > 0 ? localFrame <= effectiveEnd : frame <= packetEndFrame);

  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth="2.5"
        strokeOpacity="0.65"
        strokeDasharray={dashed ? "7 5" : undefined}
        strokeDashoffset={dashed ? -(frame * 1.4) : undefined}
      />
      {showPacket && pt && (
        <g transform={`translate(${pt.x}, ${pt.y})`}>
          <circle r="7" fill={packetColor} />
          {packetLabel && (
            <g transform="translate(0, -24)">
              <rect
                x={-(packetLabel.length * 4.8 + 10)}
                y="-12"
                width={packetLabel.length * 9.6 + 20}
                height="24"
                rx="6"
                fill="#18181b"
                stroke={packetColor}
                strokeWidth="1.5"
              />
              <text
                x="0"
                y="4"
                textAnchor="middle"
                fill="#f3f4f6"
                fontSize="13"
                fontFamily="monospace"
                fontWeight="600"
              >
                {packetLabel}
              </text>
            </g>
          )}
        </g>
      )}
    </g>
  );
};

export const StepperPills: React.FC<{
  steps: { num: number; label: string }[];
  activeIndex: number;
  accent?: string;
}> = ({ steps, activeIndex, accent = "#f59e0b" }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
    {steps.map((s, idx) => {
      const isActive = idx === activeIndex;
      return (
        <div key={s.num} style={{ display: "flex", alignItems: "center", gap: 10, opacity: isActive ? 1 : 0.45 }}>
          <span
            style={{
              fontFamily: DEFAULT_STYLE.font_serif,
              fontSize: 22,
              fontWeight: isActive ? 700 : 400,
              color: isActive ? accent : "#9ca3af",
            }}
          >
            {s.label}
          </span>
          <span
            style={{
              width: 34,
              height: 34,
              borderRadius: 99,
              border: `2px solid ${isActive ? accent : "#4b5563"}`,
              backgroundColor: isActive ? "rgba(245, 158, 11, 0.14)" : "transparent",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              fontFamily: DEFAULT_STYLE.font_mono,
              fontSize: 16,
              fontWeight: 700,
              color: isActive ? accent : "#9ca3af",
            }}
          >
            {s.num}
          </span>
        </div>
      );
    })}
  </div>
);

export const SharedStoreBar: React.FC<{
  storeName: string;
  keyValue: string;
  caption?: string;
  accent?: string;
}> = ({ storeName, keyValue, caption = "shared store", accent = "#2dd4bf" }) => (
  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 16,
        padding: "10px 20px",
        borderRadius: 12,
        border: "1.5px solid #9ca3af",
        backgroundColor: "#181a1f",
      }}
    >
      <span style={{ fontFamily: DEFAULT_STYLE.font_mono, fontSize: 18, color: "#f3f4f6", fontWeight: 600 }}>
        {storeName}
      </span>
      <span
        style={{
          fontFamily: DEFAULT_STYLE.font_mono,
          fontSize: 16,
          color: accent,
          padding: "4px 12px",
          borderRadius: 8,
          border: "1px solid #3a3a3a",
          backgroundColor: "#22252c",
        }}
      >
        {keyValue}
      </span>
    </div>
    <span style={{ fontFamily: DEFAULT_STYLE.font_serif, fontSize: 16, color: "#9ca3af" }}>{caption}</span>
  </div>
);

export const AnnotatedFormula: React.FC<{
  title?: string;
  latex: string;
  annotations?: { label: string; color?: string }[];
  activeAnnotationIdx?: number;
  resultLine?: string;
  width?: number;
  style?: any;
}> = ({ title, latex, annotations = [], activeAnnotationIdx, resultLine, width = 580, style = DEFAULT_STYLE }) => {
  const { cleanLatex, noteText } = React.useMemo(() => {
    const raw = String(latex || "").trim();
    const m = raw.match(/^(.+?)\s+(where|for|when|with)\s+(.+)$/i);
    if (m) {
      return { cleanLatex: m[1].trim(), noteText: `${m[2]} ${m[3]}`.trim() };
    }
    return { cleanLatex: raw, noteText: "" };
  }, [latex]);

  const html = React.useMemo(
    () => katex.renderToString(cleanLatex, { throwOnError: false, displayMode: true }),
    [cleanLatex]
  );

  return (
    <div
      style={{
        width,
        maxWidth: "100%",
        overflow: "hidden",
        padding: "22px 28px",
        borderRadius: 16,
        backgroundColor: "#222428",
        border: `1.5px solid ${style.border_color}`,
        display: "flex",
        flexDirection: "column",
        gap: 12,
        boxSizing: "border-box",
      }}
    >
      {title && (
        <div
          style={{
            fontFamily: style.font_serif || "Georgia, serif",
            fontSize: 22,
            color: style.text_muted,
            borderBottom: `1px solid ${style.border_color}`,
            paddingBottom: 10,
          }}
        >
          {title}
        </div>
      )}
      <div
        style={{
          fontSize: cleanLatex.length > 26 ? 24 : 30,
          color: style.text_primary,
          padding: "4px 0",
          overflowWrap: "break-word",
        }}
        dangerouslySetInnerHTML={{ __html: html }}
      />
      {noteText && (
        <div
          style={{
            fontFamily: style.font_serif || "Georgia, serif",
            fontSize: 16,
            color: style.text_muted,
            lineHeight: 1.35,
          }}
        >
          {noteText}
        </div>
      )}
      {annotations.length > 0 && (
        <div style={{ display: "flex", justifyContent: "space-around", gap: 12 }}>
          {annotations.map((a, idx) => {
            const isActive = activeAnnotationIdx === idx;
            return (
              <span
                key={idx}
                style={{
                  fontFamily: style.font_serif || "Georgia, serif",
                  fontSize: 18,
                  fontWeight: isActive ? 700 : 400,
                  color: isActive ? style.accent_primary : a.color || style.text_muted,
                  padding: isActive ? "2px 10px" : "2px 6px",
                  borderRadius: 6,
                  backgroundColor: isActive ? "rgba(245, 158, 11, 0.14)" : "transparent",
                }}
              >
                {a.label}
              </span>
            );
          })}
        </div>
      )}
      {resultLine && (
        <div
          style={{
            fontFamily: style.font_mono,
            fontSize: 22,
            fontWeight: 700,
            color: style.accent_primary,
            textAlign: "center",
            paddingTop: 4,
          }}
        >
          {resultLine}
        </div>
      )}
    </div>
  );
};

export interface ScatterPoint {
  x: number;
  y: number;
}

export const ScatterPlot: React.FC<{
  points: ScatterPoint[];
  xMax?: number;
  yMax?: number;
  xLabel?: string;
  yLabel?: string;
  line?: { m: number; b: number; label?: string; color?: string };
  showErrorSquares?: boolean;
  errorColor?: string;
  callout?: string;
  pointRevealProgress?: number; // 0..1 staggered point entrance
  lineDrawProgress?: number; // 0..1 line draw across
  squareOpacity?: number; // 0..1 smooth error square fade/scale
  width?: number;
  height?: number;
}> = ({
  points,
  xMax = 10,
  yMax = 70,
  xLabel = "x",
  yLabel = "y",
  line,
  showErrorSquares = false,
  errorColor = "#8b5cf6",
  callout,
  pointRevealProgress = 1,
  lineDrawProgress = 1,
  squareOpacity = 1,
  width = 480,
  height = 560,
}) => {
  const padL = 56;
  const padR = 24;
  const padT = 34;
  const padB = 56;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const toX = (x: number) => padL + (x / Math.max(1, xMax)) * plotW;
  const toY = (y: number) => padT + plotH - (y / Math.max(1, yMax)) * plotH;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} fill="none">
      {/* Axes */}
      <line x1={padL} y1={padT} x2={padL} y2={padT + plotH} stroke="#6b7280" strokeWidth="2" />
      <line x1={padL} y1={padT + plotH} x2={padL + plotW} y2={padT + plotH} stroke="#6b7280" strokeWidth="2" />
      <text x={padL + 10} y={padT + 14} fill="#d1d5db" fontSize="18" fontFamily="Georgia, serif">
        {yLabel}
      </text>
      <text x={padL + plotW} y={padT + plotH + 42} textAnchor="end" fill="#d1d5db" fontSize="18" fontFamily="Georgia, serif">
        {xLabel}
      </text>

      {/* Y ticks */}
      {[0, 20, 40, 60].map((v) => (
        <g key={v}>
          <line x1={padL - 5} y1={toY(v)} x2={padL + plotW} y2={toY(v)} stroke="#2d2d2d" strokeWidth="1" />
          <text x={padL - 12} y={toY(v) + 5} textAnchor="end" fill="#9ca3af" fontSize="14" fontFamily="monospace">
            {v}
          </text>
        </g>
      ))}

      {/* Squared-error boxes */}
      {line &&
        showErrorSquares &&
        squareOpacity > 0.01 &&
        points.map((pt, idx) => {
          const predY = line.m * pt.x + line.b;
          const py = toY(pt.y);
          const ly = toY(predY);
          const px = toX(pt.x);
          const side = Math.min(110, Math.abs(py - ly));
          const topY = Math.min(py, ly);
          return (
            <rect
              key={`sq-${idx}`}
              x={px - side / 2}
              y={topY}
              width={side}
              height={side}
              fill={errorColor}
              fillOpacity={0.22 * squareOpacity}
              stroke={errorColor}
              strokeOpacity={0.55 * squareOpacity}
              strokeWidth="1.2"
            />
          );
        })}

      {/* Regression / baseline line */}
      {line && lineDrawProgress > 0.01 && (
        <g>
          {(() => {
            const xEnd = xMax * 0.92 * Math.min(1, Math.max(0.02, lineDrawProgress));
            return (
              <line
                x1={toX(0)}
                y1={toY(line.b)}
                x2={toX(xEnd)}
                y2={toY(line.m * xEnd + line.b)}
                stroke={line.color || "#60a5fa"}
                strokeWidth="4"
                strokeLinecap="round"
              />
            );
          })()}
          {line.label && lineDrawProgress > 0.65 && (
            <text
              x={padL + plotW - 8}
              y={padT + plotH - 16}
              textAnchor="end"
              fill={line.color || "#60a5fa"}
              fontSize="18"
              fontFamily="Georgia, serif"
            >
              {line.label}
            </text>
          )}
        </g>
      )}

      {/* Data points */}
      {points.map((pt, idx) => {
        const thresh = (idx + 1) / Math.max(1, points.length);
        const vis = pointRevealProgress >= thresh * 0.85;
        return (
          <circle
            key={idx}
            cx={toX(pt.x)}
            cy={toY(pt.y)}
            r={vis ? 6 : 0}
            fill="#f3f4f6"
          />
        );
      })}

      {callout && (
        <text
          x={padL + 20}
          y={padT + 56}
          fill="#f59e0b"
          fontSize="20"
          fontWeight="700"
          fontFamily="Georgia, serif"
        >
          {callout}
        </text>
      )}
    </svg>
  );
};

export const BarSeries: React.FC<{
  values: number[];
  labels?: string[];
  colors?: string[];
  maxValue?: number;
  threshold?: number;
  thresholdLabel?: string;
  caption?: string;
  color?: string;
  growProgress?: number; // 0..1 staggered bar height growth
  width?: number;
  height?: number;
}> = ({
  values,
  labels,
  colors,
  maxValue,
  threshold,
  thresholdLabel,
  caption,
  color = "#8b5cf6",
  growProgress = 1,
  width = 520,
  height = 190,
}) => {
  const maxVal = Math.max(1, maxValue || 0, ...values, threshold || 0);
  const barW = Math.max(8, Math.floor((width - 24) / Math.max(1, values.length)) - 6);
  const baseH = height - (labels ? 54 : 38);
  const threshY = threshold !== undefined ? baseH - (threshold / maxVal) * (baseH - 28) : null;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} fill="none">
      {values.map((v, i) => {
        const localG = Math.min(1, Math.max(0, (growProgress * 1.4) - (i / Math.max(1, values.length)) * 0.4));
        const bh = Math.max(4, Math.round((v / maxVal) * (baseH - 28) * localG));
        const barColor = (colors && colors[i]) || color;
        const bx = 12 + i * (barW + 6);
        return (
          <g key={i}>
            <rect
              x={bx}
              y={baseH - bh}
              width={barW}
              height={bh}
              rx="3"
              fill={barColor}
              fillOpacity="0.45"
              stroke={barColor}
              strokeWidth="1.5"
            />
            {labels && labels[i] && (
              <text
                x={bx + barW / 2}
                y={baseH + 18}
                textAnchor="middle"
                fill="#d1d5db"
                fontSize="14"
                fontFamily="monospace"
              >
                {labels[i]}
              </text>
            )}
          </g>
        );
      })}
      {threshY !== null && (
        <g>
          <line x1="8" y1={threshY} x2={width - 8} y2={threshY} stroke="#f59e0b" strokeWidth="2.5" strokeDasharray="6 4" />
          {thresholdLabel && (
            <text x="16" y={Math.max(20, threshY - 10)} fill="#f59e0b" fontSize="18" fontFamily="Georgia, serif" fontWeight="700">
              {thresholdLabel}
            </text>
          )}
        </g>
      )}
      {caption && (
        <text x="12" y={height - 10} fill="#9ca3af" fontSize="16" fontFamily="Georgia, serif">
          {caption}
        </text>
      )}
    </svg>
  );
};

export const ArrayTape: React.FC<{
  items: { value: string | number; label?: string; state?: string }[];
  pointers?: { label: string; index: number; color?: string; position?: string }[];
  groups?: { start: number; end: number; label?: string; color?: string }[];
  title?: string;
  width?: number;
}> = ({ items, pointers = [], groups = [], title, width = 960 }) => {
  const n = Math.max(1, items.length);
  const padX = 24;
  const gap = n > 10 ? 6 : 10;
  const cellW = Math.min(76, Math.max(40, Math.floor((width - padX * 2 - gap * (n - 1)) / n)));
  const totalW = n * cellW + (n - 1) * gap;
  const startX = Math.max(padX, Math.floor((width - totalW) / 2));
  const cellH = 56;
  const topSpace = pointers.some((p) => (p.position || "top") === "top") ? 58 : 26;
  const botSpace = (groups.length > 0 ? 34 : 0) + (pointers.some((p) => p.position === "bottom") ? 46 : 26);
  const svgH = topSpace + cellH + botSpace;

  const stateStyle = (st?: string) => {
    switch (st) {
      case "active":
      case "mid":
        return { fill: "#f59e0b", bg: "rgba(245,158,11,0.18)", text: "#fef3c7", op: 1 };
      case "compare":
        return { fill: "#60a5fa", bg: "rgba(96,165,250,0.18)", text: "#dbeafe", op: 1 };
      case "sorted":
        return { fill: "#22c55e", bg: "rgba(34,197,94,0.18)", text: "#dcfce7", op: 1 };
      case "split":
        return { fill: "#8b5cf6", bg: "rgba(139,92,246,0.18)", text: "#ede9fe", op: 1 };
      case "discarded":
        return { fill: "#374151", bg: "rgba(55,65,81,0.15)", text: "#6b7280", op: 0.32 };
      default:
        return { fill: "#4b5563", bg: "#222428", text: "#f3f4f6", op: 1 };
    }
  };

  const topCountByIdx: Record<number, number> = {};
  const botCountByIdx: Record<number, number> = {};

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
      {title && (
        <div style={{ fontSize: 16, fontWeight: 700, color: "#9ca3af", fontFamily: "Georgia, serif", letterSpacing: "0.04em" }}>
          {title}
        </div>
      )}
      <svg width={width} height={svgH} viewBox={`0 0 ${width} ${svgH}`} fill="none">
        {items.map((item, i) => {
          const x = startX + i * (cellW + gap);
          const y = topSpace;
          const st = stateStyle(item.state);
          return (
            <g key={i} opacity={st.op}>
              <rect x={x} y={y} width={cellW} height={cellH} rx="8" fill={st.bg} stroke={st.fill} strokeWidth="2.2" />
              <text x={x + cellW / 2} y={y + 35} textAnchor="middle" fill={st.text} fontSize={cellW < 50 ? 18 : 22} fontWeight="700" fontFamily="monospace">
                {String(item.value)}
              </text>
              <text x={x + cellW / 2} y={y + cellH + 18} textAnchor="middle" fill="#6b7280" fontSize="13" fontFamily="monospace">
                {item.label ?? String(i)}
              </text>
            </g>
          );
        })}

        {groups.map((g, gi) => {
          const s = Math.max(0, Math.min(n - 1, g.start));
          const e = Math.max(s, Math.min(n - 1, g.end));
          const gx1 = startX + s * (cellW + gap);
          const gx2 = startX + e * (cellW + gap) + cellW;
          const gy = topSpace + cellH + 26;
          const gc = g.color || "#8b5cf6";
          return (
            <g key={`grp-${gi}`}>
              <path d={`M ${gx1} ${gy - 4} L ${gx1} ${gy + 4} L ${gx2} ${gy + 4} L ${gx2} ${gy - 4}`} stroke={gc} strokeWidth="2" fill="none" />
              {g.label && (
                <text x={(gx1 + gx2) / 2} y={gy + 20} textAnchor="middle" fill={gc} fontSize="14" fontWeight="700" fontFamily="monospace">
                  {g.label}
                </text>
              )}
            </g>
          );
        })}

        {pointers.map((p, pi) => {
          const idx = Math.max(0, Math.min(n - 1, p.index));
          const cx = startX + idx * (cellW + gap) + cellW / 2;
          const pos = p.position || "top";
          const pc = p.color || "#f59e0b";
          if (pos === "top") {
            const stack = topCountByIdx[idx] || 0;
            topCountByIdx[idx] = stack + 1;
            const py = topSpace - 10 - stack * 22;
            return (
              <g key={`ptr-${pi}`}>
                <text x={cx} y={py - 12} textAnchor="middle" fill={pc} fontSize="15" fontWeight="700" fontFamily="monospace">
                  {p.label}
                </text>
                {stack === 0 && <path d={`M ${cx} ${py - 6} L ${cx} ${topSpace - 4}`} stroke={pc} strokeWidth="2.2" />}
              </g>
            );
          }
          const stack = botCountByIdx[idx] || 0;
          botCountByIdx[idx] = stack + 1;
          const py = topSpace + cellH + 34 + stack * 20;
          return (
            <g key={`ptr-${pi}`}>
              <text x={cx} y={py + 14} textAnchor="middle" fill={pc} fontSize="15" fontWeight="700" fontFamily="monospace">
                {p.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};

type DivideNode = { label: string; sublabel?: string; state?: string };
export const SmoothStep: React.FC<{
  triggerFrame?: number;
  children: React.ReactNode;
}> = ({ triggerFrame = 0, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const elapsed = Math.max(0, frame - triggerFrame);
  const p = spring({ frame: elapsed, fps, config: { damping: 18, stiffness: 90, mass: 0.85 } });
  const opacity = frame < triggerFrame ? 0 : interpolate(p, [0, 1], [0, 1]);
  const ty = frame < triggerFrame ? 14 : interpolate(p, [0, 1], [14, 0]);
  return <div style={{ opacity, transform: `translateY(${ty}px)` }}>{children}</div>;
};

export const DivideTree: React.FC<{
  levels: ({ sublabel?: string; nodes: DivideNode[] } | DivideNode[])[];
  width?: number;
  height?: number;
}> = ({ levels, width = 920, height = 340 }) => {
  const L = Math.max(1, levels.length);
  const rowH = Math.floor((height - 20) / L);
  const nodeColor = (st?: string) => {
    if (st === "active") return { stroke: "#f59e0b", fill: "rgba(245,158,11,0.18)", text: "#fef3c7", op: 1 };
    if (st === "sorted") return { stroke: "#22c55e", fill: "rgba(34,197,94,0.18)", text: "#dcfce7", op: 1 };
    if (st === "dim") return { stroke: "#374151", fill: "rgba(55,65,81,0.14)", text: "#6b7280", op: 0.38 };
    return { stroke: "#60a5fa", fill: "rgba(96,165,250,0.12)", text: "#e5e7eb", op: 1 };
  };

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} fill="none">
      {levels.map((lvl, li) => {
        const nodes = Array.isArray(lvl) ? lvl : lvl.nodes;
        const count = Math.max(1, nodes.length);
        const y = 14 + li * rowH;
        const boxH = Math.min(44, Math.max(30, rowH - 22));
        const slotW = (width - 24) / count;
        const boxW = Math.min(260, Math.max(64, slotW - 14));
        return (
          <g key={`lvl-${li}`}>
            {nodes.map((node, ni) => {
              const cx = 12 + slotW * (ni + 0.5);
              const x = cx - boxW / 2;
              const st = nodeColor(node.state);
              const nextRaw = levels[li + 1];
              const nextNodes = nextRaw ? (Array.isArray(nextRaw) ? nextRaw : nextRaw.nodes) : undefined;
              const leftChildIdx = ni * 2;
              const rightChildIdx = ni * 2 + 1;
              const nextSlotW = nextNodes ? (width - 24) / Math.max(1, nextNodes.length) : 0;
              const nextY = 14 + (li + 1) * rowH;
              return (
                <g key={`n-${li}-${ni}`} opacity={st.op}>
                  {nextNodes && nextNodes[leftChildIdx] && (
                    <line x1={cx} y1={y + boxH} x2={12 + nextSlotW * (leftChildIdx + 0.5)} y2={nextY} stroke="#374151" strokeWidth="1.6" />
                  )}
                  {nextNodes && nextNodes[rightChildIdx] && (
                    <line x1={cx} y1={y + boxH} x2={12 + nextSlotW * (rightChildIdx + 0.5)} y2={nextY} stroke="#374151" strokeWidth="1.6" />
                  )}
                  <rect x={x} y={y} width={boxW} height={boxH} rx="7" fill={st.fill} stroke={st.stroke} strokeWidth="1.8" />
                  <text x={cx} y={y + boxH / 2 + 5} textAnchor="middle" fill={st.text} fontSize={boxW < 100 ? 13 : 15} fontWeight="700" fontFamily="monospace">
                    {node.label}
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
};

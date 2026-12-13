import React from "react";
import { DEFAULT_STYLE, VideoStyleTokens } from "../design/tokens";

export const EditorialSpreadLayout: React.FC<{
  left?: React.ReactNode;
  center: React.ReactNode;
  right?: React.ReactNode;
  style?: VideoStyleTokens;
}> = ({ left, center, right, style = DEFAULT_STYLE }) => {
  return (
    <div
      style={{
        width: 1720,
        height: 820,
        display: "grid",
        gridTemplateColumns: left && right ? "1fr 1.35fr 1fr" : left || right ? "1fr 1.25fr" : "1fr",
        gap: 36,
        alignItems: "center",
        fontFamily: style.font_sans,
      }}
    >
      {left && <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>{left}</div>}
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 24 }}>
        {center}
      </div>
      {right && <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>{right}</div>}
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
      <svg width="260" height="250" viewBox="0 0 260 250" fill="none">
        {/* Desk */}
        <rect x="28" y="172" width="204" height="10" rx="3" fill="#262626" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="48" y1="182" x2="48" y2="232" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="212" y1="182" x2="212" y2="232" stroke="#9ca3af" strokeWidth="2.5" />
        {/* Laptop */}
        <path d="M150 172 L188 172 L202 126 L166 126 Z" fill="#262626" stroke="#f3f4f6" strokeWidth="2.5" />
        <line x1="138" y1="172" x2="190" y2="172" stroke="#f3f4f6" strokeWidth="3" />
        {/* Stool */}
        <rect x="46" y="198" width="52" height="8" rx="3" fill="#262626" stroke="#9ca3af" strokeWidth="2" />
        <line x1="60" y1="206" x2="54" y2="234" stroke="#9ca3af" strokeWidth="2.5" />
        <line x1="84" y1="206" x2="90" y2="234" stroke="#9ca3af" strokeWidth="2.5" />
        {/* Torso */}
        <path d="M62 172 C62 132, 108 132, 108 172 Z" fill={accent} stroke="#f3f4f6" strokeWidth="2.5" />
        {/* Arms */}
        {pose === "typing" ? (
          <path d="M92 146 L142 164" stroke="#e5c19c" strokeWidth="8" strokeLinecap="round" />
        ) : (
          <>
            <path d="M68 148 L36 124 L42 106" stroke="#e5c19c" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M104 148 L136 124 L130 106" stroke="#e5c19c" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          </>
        )}
        {/* Head */}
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
        width: 380,
        minHeight: 460,
        borderRadius: 28,
        border: `2px solid ${style.text_muted}`,
        backgroundColor: "#161616",
        padding: "24px 26px",
        display: "flex",
        flexDirection: "column",
        gap: 18,
      }}
    >
      <div style={{ fontSize: 24, fontWeight: 600, color: style.text_primary, textAlign: "center", borderBottom: `1px solid ${style.border_color}`, paddingBottom: 12 }}>
        {appTitle}
      </div>
      <div style={{ fontSize: 16, color: style.text_muted, fontFamily: style.font_mono }}>input</div>
      <div style={{ padding: "12px 16px", borderRadius: 10, backgroundColor: style.surface_color, border: `1px solid ${style.border_color}`, fontSize: 20, color: style.text_primary }}>
        {promptText}
      </div>
      <div style={{ fontSize: 16, color: style.text_muted, fontFamily: style.font_mono }}>output</div>
      <div style={{ fontSize: 21, color: style.text_primary, lineHeight: 1.45 }}>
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
      <svg width="240" height="240" viewBox="0 0 240 240" fill="none">
        <rect x="40" y="24" width="120" height="190" rx="10" fill="#262626" stroke={powered ? "#f3f4f6" : "#ef4444"} strokeWidth="2.5" />
        {[0, 1, 2, 3].map((row) => (
          <g key={row}>
            <rect x="54" y={40 + row * 42} width="92" height="28" rx="4" fill="#1e1e1e" stroke="#3a3a3a" strokeWidth="1.5" />
            <circle cx="68" cy={54 + row * 42} r="4" fill={powered && row < activeLeds ? "#22c55e" : "#4b5563"} />
            <line x1="82" y1={54 + row * 42} x2="132" y2={54 + row * 42} stroke="#4b5563" strokeWidth="2.5" />
          </g>
        ))}
        {/* Power cord */}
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
  tilt?: number; // -1 (left heavy) to +1 (right heavy)
}> = ({ leftLabel, leftValue, rightLabel, rightValue, tilt = -0.35 }) => {
  const angle = Math.max(-18, Math.min(18, tilt * 18));
  return (
    <svg width="460" height="260" viewBox="0 0 460 260" fill="none">
      {/* Base & pillar */}
      <rect x="170" y="220" width="120" height="12" rx="4" fill="#3a3a3a" />
      <line x1="230" y1="60" x2="230" y2="220" stroke="#9ca3af" strokeWidth="4" />
      <polygon points="230,44 218,64 242,64" fill="#f59e0b" />
      {/* Tilting beam */}
      <g transform={`rotate(${angle}, 230, 66)`}>
        <line x1="80" y1="66" x2="380" y2="66" stroke="#f3f4f6" strokeWidth="4" strokeLinecap="round" />
        {/* Left pan */}
        <line x1="95" y1="66" x2="70" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <line x1="95" y1="66" x2="120" y2="140" stroke="#9ca3af" strokeWidth="2" />
        <rect x="52" y="114" width="86" height="26" rx="4" fill="#38bdf8" fillOpacity="0.85" />
        <text x="95" y="168" textAnchor="middle" fill="#f3f4f6" fontSize="20" fontFamily="monospace">{leftValue}</text>
        <text x="95" y="192" textAnchor="middle" fill="#9ca3af" fontSize="16">{leftLabel}</text>
        {/* Right pan */}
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
  value: number; // 0..1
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

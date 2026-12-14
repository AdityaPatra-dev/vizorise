export interface VideoStyleTokens {
  bg_color: string;
  surface_color: string;
  border_color: string;
  text_primary: string;
  text_muted: string;
  accent_primary: string;
  semantic_palette: Record<string, string>;
  font_sans: string;
  font_mono: string;
  font_serif?: string;
}

export const DEFAULT_STYLE: VideoStyleTokens = {
  bg_color: "#1e1e1e",
  surface_color: "#262626",
  border_color: "#3a3a3a",
  text_primary: "#f3f4f6",
  text_muted: "#9ca3af",
  accent_primary: "#f59e0b",
  semantic_palette: {
    q: "#38bdf8",
    k: "#a855f7",
    v: "#22c55e",
    warn: "#ef4444",
  },
  font_sans: "'Noto Sans', system-ui, sans-serif",
  font_mono: "'JetBrains Mono', ui-monospace, SFMono-Regular, monospace",
  font_serif: "'Georgia', 'Noto Serif', 'Liberation Serif', serif",
};

export interface AnimationBeatProps {
  beat_id: string;
  start_frame: number;
  end_frame: number;
  active_elements: string[];
  exit_elements?: string[];
  element_states: Record<string, string>;
  element_slots?: Record<string, string>;
  element_positions?: Record<string, Record<string, number>>;
  visual_intent: string;
}

export interface PersistentElementProps {
  element_id: string;
  kind: string;
  label?: string | null;
  zone?: string;
  parent_id?: string | null;
  enter_word_index?: number | null;
  exit_word_index?: number | null;
}

export interface CameraMomentProps {
  frame: number;
  scale: number;
  translate_x: number;
  translate_y: number;
  focus_element?: string | null;
  intent?: string;
}

export interface VizoriseSceneProps {
  scene_id: string;
  title: string;
  objective: string;
  visual_metaphor: string;
  duration_frames: number;
  fps: number;
  style: VideoStyleTokens;
  beats: AnimationBeatProps[];
  persistent_elements?: PersistentElementProps[];
  camera_moments?: CameraMomentProps[];
  archetype?: string;
  visual_payload?: Record<string, any>;
}

/** Clamped interpolate helper that prevents non-monotonic inputRange crashes. */
export function safeInterpolate(
  frame: number,
  startFrame: number,
  endFrame: number,
  outStart: number,
  outEnd: number
): number {
  const safeEnd = endFrame > startFrame ? endFrame : startFrame + 1;
  if (frame <= startFrame) return outStart;
  if (frame >= safeEnd) return outEnd;
  const t = (frame - startFrame) / (safeEnd - startFrame);
  return outStart + t * (outEnd - outStart);
}

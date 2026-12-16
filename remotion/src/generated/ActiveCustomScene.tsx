import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { CameraViewport, StageSlot } from "../components/CameraViewport";
import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";
import { EditorialBackdrop, EditorialSpreadLayout, ArrayTape, DivideTree, HatchedBar, UnitGrid, LegendPill, CodeWindow, DataTableCard, RingGauge, StepperPills, AnnotatedFormula, ScatterPlot, BarSeries } from "../illustrations/EditorialKit";
import { ArrowRight, CheckCircle2, AlertTriangle, Search } from "lucide-react";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const theme = { ...DEFAULT_STYLE, ...(props.style || {}) };
  const visual_payload = (props.visual_payload || {}) as any;
  const arr = visual_payload.array || [];
  const steps = visual_payload.steps || [];
  const code_lines = visual_payload.code_lines || [];
  const eqs = visual_payload.equations || [];
  const max_w = 1080;
  const max_h = 380;
  return (
    <EditorialBackdrop title={props.title} badge={props.objective} progress={frame / Math.max(1, props.duration_frames)} style={theme}>
      <CameraViewport>
        <StageSlot keyframes={[{ frame: 0, slot: "main" }]}>
          <ArrayTape items={arr.map((v: number, i: number) => ({ value: v, label: `${v}`, state: i === 0 ? "active" : "default" }))} width={max_w} />
        </StageSlot>
        <StageSlot keyframes={[{ frame: 0, slot: "dock_tl" }]}>
          <LegendPill label="Cards" color="#f3f4f6" active={true} />
        </StageSlot>
        <StageSlot keyframes={[{ frame: 0, slot: "dock_tr" }]}>
          <CodeWindow filename="merge_sort.py" lines={code_lines.map((t: string, i: number) => ({ num: i + 1, text: t, activeLine: 0 }))} width={max_w * 0.48} />
        </StageSlot>
        <StageSlot keyframes={[{ frame: 0, slot: "dock_bl" }]}>
          <AnnotatedFormula title="Recurrence" latex={eqs[0]} width={max_w * 0.3} />
        </StageSlot>
        <StageSlot keyframes={[{ frame: 0, slot: "dock_br" }]}>
          <DataTableCard badge="T(8)=15" headers={["Level", "T(n)", "Work"]} rows={steps.map((s: any, i: number) => ({ cells: [i + 1, `2^T(${8/Math.pow(2,i)})`, `O(n log n)`] }))} accent="#f59e0b" width={max_w * 0.22} />
        </StageSlot>
        <StageSlot keyframes={[{ frame: 0, slot: "hidden" }]}>
          <UnitGrid total={8} active={0} columns={8} color="#f3f4f6" shape="circle" size={18} />
        </StageSlot>
      </CameraViewport>
    </EditorialBackdrop>
  );
};
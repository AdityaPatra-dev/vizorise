import React from "react";
import { DEFAULT_STYLE, VizoriseSceneProps } from "../design/tokens";
import { EditorialBackdrop } from "../illustrations/EditorialKit";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  const style = { ...DEFAULT_STYLE, ...(props.style || {}) };
  return (
    <EditorialBackdrop style={style}>
      <div />
    </EditorialBackdrop>
  );
};

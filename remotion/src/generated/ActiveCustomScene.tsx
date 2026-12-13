import React from "react";
import { EditorialScene } from "../archetypes/EditorialScenes";
import { VizoriseSceneProps } from "../design/tokens";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  return <EditorialScene {...props} />;
};

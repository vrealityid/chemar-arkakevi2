import type { DetailedHTMLProps, HTMLAttributes } from "react";

export interface ModelViewerElement extends HTMLElement {
  src?: string;
  iosSrc?: string;
  alt?: string;
  ar?: boolean;
  arModes?: string;
  autoplay?: boolean;
  autoRotate?: boolean;
  cameraControls?: boolean;
  cameraOrbit?: string;
  cameraTarget?: string;
  fieldOfView?: string;
  currentTime: number;
  duration: number;
  paused: boolean;
  timeScale: number;
  canActivateAR?: boolean;
  play: (options?: { repetitions?: number }) => void;
  pause: () => void;
  activateAR: () => Promise<void>;
  resetTurntableRotation?: () => void;
  getCameraOrbit?: () => { theta: number; phi: number; radius: number };
  getCameraTarget?: () => { x: number; y: number; z: number };
  getFieldOfView?: () => number;
}

declare module "react" {
  namespace JSX {
    interface IntrinsicElements {
      "model-viewer": DetailedHTMLProps<
        HTMLAttributes<ModelViewerElement> & {
          src?: string;
          "ios-src"?: string;
          alt?: string;
          ar?: boolean | string;
          "ar-modes"?: string;
          "ar-scale"?: string;
          autoplay?: boolean | string;
          "auto-rotate"?: boolean | string;
          "camera-controls"?: boolean | string;
          "camera-orbit"?: string;
          "camera-target"?: string;
          "disable-zoom"?: boolean | string;
          "min-camera-orbit"?: string;
          "max-camera-orbit"?: string;
          "shadow-intensity"?: string;
          "environment-image"?: string;
          exposure?: string;
          "interaction-prompt"?: string;
          "touch-action"?: string;
          loading?: "auto" | "lazy" | "eager";
          reveal?: "auto" | "manual";
        },
        ModelViewerElement
      >;
    }
  }
}

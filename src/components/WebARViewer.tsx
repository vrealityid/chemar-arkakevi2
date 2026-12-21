"use client";

import { useEffect, useRef, useState } from "react";
import {
  Camera,
  CameraOff,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  Power,
  RotateCcw,
  Smartphone,
  ZoomIn,
} from "lucide-react";
import type { ChemistryModule, Lang, ProcessStage } from "@/data/modules";
import type { ModelViewerElement } from "@/types/model-viewer";
import { StructureGlyph, hasStructureGlyph } from "./StructureGlyph";

interface WebARViewerProps {
  moduleData: ChemistryModule;
  lang: Lang;
  onAr2AcidChange?: (mode: "hno3" | "ch3cooh") => void;
}

const LOCKED_PLAYBACK_SPEED = 1;
const SIM_FPS = 16;

export function WebARViewer({ moduleData, lang, onAr2AcidChange }: WebARViewerProps) {
  const viewerRef = useRef<ModelViewerElement | null>(null);
  const stageContainerRef = useRef<HTMLDivElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [mvReady, setMvReady] = useState(false);
  const [isPlaying, setIsPlaying] = useState(true);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(moduleData.durationSeconds);
  const [cameraMode, setCameraMode] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [ar1AcidMode, setAr1AcidMode] = useState<"hno3" | "ch3cooh" | "both">("hno3");
  const [ar1SwitchOn, setAr1SwitchOn] = useState(false);
  const [ar2AcidMode, setAr2AcidMode] = useState<"hno3" | "ch3cooh">("hno3");
  const [ar3AcidMode, setAr3AcidMode] = useState<"hno3" | "ch3cooh" | "both">("both");
  const [ar4ViewMode, setAr4ViewMode] = useState<"titration" | "single">("titration");
  const [activeCameraPreset, setActiveCameraPreset] = useState<string>("full");
  const [modelError, setModelError] = useState<string | null>(null);
  const [isIOS, setIsIOS] = useState(false);
  const [isCompactViewport, setIsCompactViewport] = useState(false);
  const pendingSeekRef = useRef<number | null>(null);

  // Detect iOS / iPadOS (including iPadOS 13+ desktop UA) and compact mobile portrait viewports
  useEffect(() => {
    const ua = navigator.userAgent || "";
    const iosDevice =
      (/iPad|iPhone|iPod/.test(ua) && !("MSStream" in window)) ||
      (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    setIsIOS(iosDevice);

    const mq = window.matchMedia("(max-width: 639px)");
    const updateCompact = () => setIsCompactViewport(mq.matches);
    updateCompact();
    if (typeof mq.addEventListener === "function") {
      mq.addEventListener("change", updateCompact);
      return () => mq.removeEventListener("change", updateCompact);
    }
    mq.addListener(updateCompact);
    return () => mq.removeListener(updateCompact);
  }, []);

  // Client-only import of <model-viewer>
  useEffect(() => {
    let active = true;
    import("@google/model-viewer")
      .then(() => {
        if (active) setMvReady(true);
      })
      .catch(() => {
        if (active) setMvReady(false);
      });
    return () => {
      active = false;
    };
  }, []);

  // Reset playback state when switching modules
  useEffect(() => {
    const compact = typeof window !== "undefined" && window.innerWidth < 640;
    const initialOrbit =
      moduleData.id === "ar1"
        ? compact
          ? "0deg 74deg 0.80m"
          : "0deg 74deg 0.72m"
        : moduleData.id === "ar3"
          ? compact
            ? "0deg 72deg 0.98m"
            : "0deg 72deg 0.78m"
          : moduleData.id === "ar4" && compact
            ? "16deg 76deg 1.30m"
            : moduleData.cameraOrbit;
    const initialTarget =
      moduleData.id === "ar1"
        ? "0m 0.168m 0m"
        : moduleData.id === "ar3"
          ? "0m 0.12m 0m"
          : moduleData.cameraTarget;
    const initialDuration =
      moduleData.id === "ar1" || moduleData.id === "ar3" ? 24 : moduleData.durationSeconds;

    setCurrentTime(0);
    setDuration(initialDuration);
    setIsPlaying(true);
    setAr1AcidMode("hno3");
    setAr1SwitchOn(false);
    setAr2AcidMode("hno3");
    onAr2AcidChange?.("hno3");
    setAr3AcidMode("both");
    setAr4ViewMode("titration");
    setActiveCameraPreset("full");
    setModelError(null);
    pendingSeekRef.current = null;
    const el = viewerRef.current;
    if (el) {
      el.currentTime = 0;
      el.timeScale = LOCKED_PLAYBACK_SPEED;
      el.setAttribute("camera-orbit", initialOrbit);
      el.setAttribute("camera-target", initialTarget);
      el.setAttribute("field-of-view", "auto");
      el.play?.();
    }
  }, [moduleData.id, moduleData.durationSeconds, moduleData.cameraOrbit, moduleData.cameraTarget]);

  // Lock playback speed across all mode/model changes
  useEffect(() => {
    const el = viewerRef.current;
    if (el && mvReady) {
      el.timeScale = LOCKED_PLAYBACK_SPEED;
    }
  }, [mvReady, ar1AcidMode, ar1SwitchOn, ar2AcidMode, ar3AcidMode, ar4ViewMode, moduleData.id]);

  // Restore animation timestamp & clear/report load errors after switching sub-models
  useEffect(() => {
    const el = viewerRef.current;
    if (!el || !mvReady) return;
    const handleLoad = () => {
      setModelError(null);
      el.timeScale = LOCKED_PLAYBACK_SPEED;
      if (pendingSeekRef.current !== null) {
        const targetTime = pendingSeekRef.current;
        el.currentTime = targetTime;
        setCurrentTime(targetTime);
        if (targetTime === 0) {
          el.play?.();
          setIsPlaying(true);
        }
        pendingSeekRef.current = null;
      }
    };
    const handleError = () => {
      setModelError(
        lang === "id"
          ? "Model 3D gagal dimuat dari server. Periksa koneksi jaringan atau konfigurasi hosting untuk folder /models/."
          : "Failed to load the 3D model from the server. Check network or hosting configuration for /models/."
      );
    };
    el.addEventListener("load", handleLoad);
    el.addEventListener("error", handleError);
    return () => {
      el.removeEventListener("load", handleLoad);
      el.removeEventListener("error", handleError);
    };
  }, [mvReady, ar1AcidMode, ar1SwitchOn, ar2AcidMode, ar3AcidMode, ar4ViewMode, moduleData.id, lang]);

  // Poll model-viewer currentTime smoothly for scrubber & stage highlight
  useEffect(() => {
    if (!mvReady) return;
    const interval = setInterval(() => {
      const el = viewerRef.current;
      if (!el) return;
      if (typeof el.duration === "number" && el.duration > 0) {
        setDuration(el.duration);
      }
      if (typeof el.currentTime === "number") {
        setCurrentTime(el.currentTime);
      }
      if (typeof el.paused === "boolean") {
        setIsPlaying(!el.paused);
      }
    }, 150);
    return () => clearInterval(interval);
  }, [mvReady]);

  // Manage webcam stream for "Mode Kamera" fallback
  useEffect(() => {
    if (!cameraMode) {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
      return;
    }

    let cancelled = false;
    const startCamera = async () => {
      setCameraError(null);
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" } },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      } catch {
        if (!cancelled) {
          setCameraMode(false);
          setCameraError(
            lang === "id"
              ? "Kamera tidak dapat diakses. Pastikan izin kamera aktif dan halaman dibuka lewat HTTPS atau tab penuh."
              : "Camera unavailable. Please allow camera permission and open over HTTPS or a full browser tab."
          );
        }
      }
    };

    startCamera();
    return () => {
      cancelled = true;
    };
  }, [cameraMode, lang]);

  // Listen for native fullscreen exit & Escape key for CSS fullscreen fallback (iOS Safari / iframes)
  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isFullscreen && !document.fullscreenElement) {
        setIsFullscreen(false);
      }
    };
    document.addEventListener("fullscreenchange", onFsChange);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("fullscreenchange", onFsChange);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [isFullscreen]);

  const togglePlay = () => {
    const el = viewerRef.current;
    if (!el) return;
    if (el.paused) {
      el.play();
      setIsPlaying(true);
    } else {
      el.pause();
      setIsPlaying(false);
    }
  };

  const replayAnimation = () => {
    const el = viewerRef.current;
    if (!el) return;
    el.currentTime = 0;
    el.play();
    setCurrentTime(0);
    setIsPlaying(true);
  };

  const seekTo = (seconds: number) => {
    const el = viewerRef.current;
    if (!el) return;
    el.currentTime = seconds;
    setCurrentTime(seconds);
  };

  // Zoom anchored at a screen point (cursor / pinch midpoint): the world point under the
  // pointer stays fixed on screen while the camera radius changes, so users can zoom straight
  // into whatever they are pointing at instead of always zooming to the model center.
  const camGoalRef = useRef<{
    stamp: number;
    theta: number;
    phi: number;
    radius: number;
    tx: number;
    ty: number;
    tz: number;
  } | null>(null);

  const zoomAtPoint = (factor: number, clientX?: number, clientY?: number) => {
    const el = viewerRef.current;
    if (!el || !el.getCameraOrbit || !el.getCameraTarget) return;
    const now = performance.now();
    let g = camGoalRef.current;
    if (!g || now - g.stamp > 450) {
      const o = el.getCameraOrbit();
      const t = el.getCameraTarget();
      g = { stamp: now, theta: o.theta, phi: o.phi, radius: o.radius, tx: t.x, ty: t.y, tz: t.z };
    }
    const rect = el.getBoundingClientRect();
    const nx = clientX === undefined ? 0 : ((clientX - rect.left) / rect.width) * 2 - 1;
    const ny = clientY === undefined ? 0 : 1 - ((clientY - rect.top) / rect.height) * 2;
    const fovDeg = el.getFieldOfView ? el.getFieldOfView() : 30;
    const halfH = Math.tan((fovDeg * Math.PI) / 360);
    const aspect = rect.width / Math.max(1, rect.height);

    const newRadius = Math.min(2.6, Math.max(0.1, g.radius * factor));
    const k = 1 - newRadius / g.radius;
    const sinP = Math.sin(g.phi);
    const cosP = Math.cos(g.phi);
    const sinT = Math.sin(g.theta);
    const cosT = Math.cos(g.theta);
    // Camera basis: right = (cosT, 0, -sinT); up = (-cosP sinT, sinP, -cosP cosT)
    const offX = nx * g.radius * halfH * aspect;
    const offY = ny * g.radius * halfH;
    const px = cosT * offX + -cosP * sinT * offY;
    const py = sinP * offY;
    const pz = -sinT * offX + -cosP * cosT * offY;

    g.tx += px * k;
    g.ty += py * k;
    g.tz += pz * k;
    g.radius = newRadius;
    g.stamp = now;
    camGoalRef.current = g;

    el.setAttribute("camera-orbit", `${g.theta}rad ${g.phi}rad ${g.radius}m`);
    el.setAttribute("camera-target", `${g.tx}m ${g.ty}m ${g.tz}m`);
    el.setAttribute("field-of-view", "auto");
    setActiveCameraPreset("custom");
  };

  const zoomAtPointRef = useRef(zoomAtPoint);
  zoomAtPointRef.current = zoomAtPoint;

  // Mouse wheel / trackpad pinch (laptop) and two-finger pinch (phone / tablet)
  useEffect(() => {
    const el = viewerRef.current;
    if (!el || !mvReady) return;

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1;
      const dy = e.deltaY * unit;
      const speed = e.ctrlKey ? 0.012 : 0.0016;
      const factor = Math.exp(Math.max(-220, Math.min(220, dy)) * speed);
      zoomAtPointRef.current(factor, e.clientX, e.clientY);
    };

    const pts = new Map<number, { x: number; y: number }>();
    let lastDist = 0;
    const dist = () => {
      const [a, b] = Array.from(pts.values());
      return Math.hypot(a.x - b.x, a.y - b.y);
    };
    const onDown = (e: PointerEvent) => {
      if (e.pointerType === "mouse") return;
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pts.size === 2) lastDist = dist();
    };
    const onMove = (e: PointerEvent) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pts.size !== 2) return;
      const d = dist();
      if (lastDist > 0 && d > 0) {
        const [a, b] = Array.from(pts.values());
        const ratio = Math.max(0.8, Math.min(1.25, lastDist / d));
        zoomAtPointRef.current(ratio, (a.x + b.x) / 2, (a.y + b.y) / 2);
      }
      lastDist = d;
    };
    const onUp = (e: PointerEvent) => {
      pts.delete(e.pointerId);
      lastDist = 0;
    };

    el.addEventListener("wheel", onWheel, { passive: false });
    el.addEventListener("pointerdown", onDown);
    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerup", onUp);
    el.addEventListener("pointercancel", onUp);
    return () => {
      el.removeEventListener("wheel", onWheel);
      el.removeEventListener("pointerdown", onDown);
      el.removeEventListener("pointermove", onMove);
      el.removeEventListener("pointerup", onUp);
      el.removeEventListener("pointercancel", onUp);
    };
  }, [mvReady]);

  const handleZoomIn = () => {
    zoomAtPoint(0.78);
  };

  const applyCameraPreset = (presetId: string, orbit: string, target: string) => {
    const el = viewerRef.current;
    setActiveCameraPreset(presetId);
    if (!el) return;
    el.setAttribute("camera-orbit", orbit);
    el.setAttribute("camera-target", target);
    el.setAttribute("field-of-view", "auto");
  };

  const defaultCameraOrbit = (() => {
    if (moduleData.id === "ar1") {
      if (ar1AcidMode !== "both") {
        return isCompactViewport ? "0deg 74deg 0.80m" : "0deg 74deg 0.72m";
      }
      return isCompactViewport ? "0deg 74deg 1.18m" : moduleData.cameraOrbit;
    }
    if (moduleData.id === "ar3") {
      if (ar3AcidMode !== "both") {
        return isCompactViewport ? "0deg 74deg 0.68m" : "0deg 74deg 0.58m";
      }
      return isCompactViewport ? "0deg 72deg 0.98m" : moduleData.cameraOrbit;
    }
    if (moduleData.id === "ar4") {
      if (ar4ViewMode === "single") {
        return isCompactViewport ? "0deg 74deg 0.50m" : "0deg 74deg 0.42m";
      }
      return isCompactViewport ? "16deg 76deg 1.30m" : moduleData.cameraOrbit;
    }
    return moduleData.cameraOrbit;
  })();

  const defaultCameraTarget =
    moduleData.id === "ar1" && ar1AcidMode !== "both"
      ? "0m 0.168m 0m"
      : moduleData.id === "ar3" && ar3AcidMode !== "both"
        ? "0m 0.12m 0m"
        : moduleData.id === "ar4" && ar4ViewMode === "single"
          ? "0m 0.12m 0m"
          : moduleData.cameraTarget;

  // Keep default full-view camera synced if viewport orientation/width crosses mobile breakpoint
  useEffect(() => {
    const el = viewerRef.current;
    if (!el || !mvReady || activeCameraPreset !== "full") return;
    el.setAttribute("camera-orbit", defaultCameraOrbit);
    el.setAttribute("camera-target", defaultCameraTarget);
  }, [defaultCameraOrbit, defaultCameraTarget, mvReady, activeCameraPreset]);

  const handleResetCamera = () => {
    const el = viewerRef.current;
    setActiveCameraPreset("full");
    if (!el) return;
    el.setAttribute("camera-orbit", defaultCameraOrbit);
    el.setAttribute("camera-target", defaultCameraTarget);
    el.setAttribute("field-of-view", "auto");
    el.resetTurntableRotation?.();
  };

  const selectAr1Mode = (nextMode: "hno3" | "ch3cooh" | "both") => {
    if (nextMode === ar1AcidMode) return;
    pendingSeekRef.current = 0;
    setCurrentTime(0);
    setDuration(nextMode === "both" ? 42 : 24);
    setAr1AcidMode(nextMode);
    setIsPlaying(true);
    const nextOrbit =
      nextMode === "both"
        ? isCompactViewport
          ? "0deg 74deg 1.18m"
          : "0deg 74deg 0.96m"
        : isCompactViewport
          ? "0deg 74deg 0.80m"
          : "0deg 74deg 0.72m";
    const nextTarget = nextMode === "both" ? "0m 0.15m 0m" : "0m 0.168m 0m";
    applyCameraPreset("full", nextOrbit, nextTarget);
  };

  const selectAr3Mode = (nextMode: "hno3" | "ch3cooh" | "both") => {
    if (nextMode === ar3AcidMode) return;
    pendingSeekRef.current = 0;
    setCurrentTime(0);
    setDuration(24);
    setAr3AcidMode(nextMode);
    setIsPlaying(true);
    const nextOrbit =
      nextMode === "both"
        ? isCompactViewport
          ? "0deg 72deg 0.98m"
          : moduleData.cameraOrbit
        : isCompactViewport
          ? "0deg 74deg 0.68m"
          : "0deg 74deg 0.58m";
    const nextTarget = nextMode === "both" ? moduleData.cameraTarget : "0m 0.12m 0m";
    applyCameraPreset("full", nextOrbit, nextTarget);
  };

  const toggleFullscreen = async () => {
    const container = stageContainerRef.current;
    if (!container) return;
    if (document.fullscreenElement) {
      await document.exitFullscreen?.();
      setIsFullscreen(false);
      return;
    }
    if (isFullscreen) {
      setIsFullscreen(false);
      return;
    }
    if (document.fullscreenEnabled && typeof container.requestFullscreen === "function") {
      try {
        await Promise.race([
          container.requestFullscreen(),
          new Promise<void>((resolve) => setTimeout(resolve, 180)),
        ]);
        if (document.fullscreenElement) {
          return;
        }
      } catch {
        // Fall through to CSS fixed fullscreen fallback (iPhone Safari / restricted iframes)
      }
    }
    setIsFullscreen(true);
  };

  const handleActivateAR = async () => {
    const el = viewerRef.current;
    if (!el) return;
    if (el.canActivateAR === false) {
      setCameraMode(true);
      return;
    }
    try {
      await el.activateAR();
    } catch {
      // On desktop/non-AR browsers, fall back cleanly to Mode Kamera
      setCameraMode(true);
    }
  };

  // Cache-bust updated v2.2 continuous GLB/USDZ binaries cleanly for returning browsers
  const resolveModelAsset = (ext: "glb" | "usdz") => {
    let base: string;
    if (moduleData.id === "ar1") {
      const suf = ar1SwitchOn ? "" : "_off";
      if (ar1AcidMode === "hno3") base = `/models/ar1_hno3${suf}.${ext}`;
      else if (ar1AcidMode === "ch3cooh") base = `/models/ar1_ch3cooh${suf}.${ext}`;
      else base = `/models/ar1_acid_dissociation${suf}.${ext}`;
    } else if (moduleData.id === "ar2" && ar2AcidMode === "ch3cooh") {
      base = `/models/ar2_ch3cooh.${ext}`;
    } else if (moduleData.id === "ar3") {
      if (ar3AcidMode === "hno3") base = `/models/ar3_hno3.${ext}`;
      else if (ar3AcidMode === "ch3cooh") base = `/models/ar3_ch3cooh.${ext}`;
      else base = ext === "glb" ? moduleData.glbPath : moduleData.usdzPath;
    } else if (moduleData.id === "ar4" && ar4ViewMode === "single") {
      base = `/models/ar4_single_mechanism.${ext}`;
    } else {
      base = ext === "glb" ? moduleData.glbPath : moduleData.usdzPath;
    }
    return `${base}?v=22d`;
  };

  const activeGlbSrc = resolveModelAsset("glb");
  const activeUsdzSrc = resolveModelAsset("usdz");

  // (Timestamps and numeric seconds removed per client revision)

  // Process stages adapting cleanly per sub-mode (ZERO numeric seconds displayed per client revision)
  const activeStages: ProcessStage[] = (() => {
    if (moduleData.id === "ar1" && ar1AcidMode === "hno3") {
      return [
        {
          id: "ar1-hno3-s1",
          timeSeconds: 0,
          label: { id: "1. Tersebar Merata di Air", en: "1. Evenly Dispersed in Water" },
          description: {
            id: "Molekul HNO₃ dan H₂O tersebar merata dengan gerak acak di dalam gelas.",
            en: "HNO₃ and H₂O molecules are evenly dispersed with random motion inside the beaker.",
          },
          cameraOrbit: "0deg 74deg 0.72m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Zoom Larutan", en: "Zoom Solution" },
        },
        {
          id: "ar1-hno3-s2",
          timeSeconds: 4.5,
          label: { id: "2. Transfer H⁺ → [H₃O]⁺ Sempurna", en: "2. Complete H⁺ → [H₃O]⁺ Transfer" },
          description: {
            id: "H₂O mendekat & menempel pada HNO₃ lalu melepas H membentuk 8 pasang [H₃O]⁺ dan [NO₃]⁻.",
            en: "H₂O contacts HNO₃ before proton transfer, forming 8 complete [H₃O]⁺ and [NO₃]⁻ ion pairs.",
          },
          cameraOrbit: "-6deg 76deg 0.44m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Zoom Ionisasi", en: "Zoom Ionization" },
        },
        {
          id: "ar1-hno3-s3",
          timeSeconds: 13,
          label: {
            id: ar1SwitchOn ? "3. Saklar ON · Migrasi & Lampu Terang" : "3. Saklar OFF · Ion Acak & Lampu Mati",
            en: ar1SwitchOn ? "3. Switch ON · Migration & Bright Bulb" : "3. Switch OFF · Random Ions & Bulb Off",
          },
          description: {
            id: ar1SwitchOn
              ? "[H₃O]⁺ menuju elektroda (−) dan [NO₃]⁻ menuju (+); lampu menyala 100% terang."
              : "Saklar masih mati: ion tetap tersebar acak tanpa migrasi ke kutub dan lampu padam.",
            en: ar1SwitchOn
              ? "[H₃O]⁺ migrates to (−) and [NO₃]⁻ to (+); bulb glows at 100% brightness."
              : "Switch is OFF: ions remain randomly dispersed without electrode migration and bulb stays off.",
          },
          cameraOrbit: "0deg 74deg 0.70m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Migrasi & Bohlam", en: "Migration & Bulb" },
        },
      ];
    }
    if (moduleData.id === "ar1" && ar1AcidMode === "ch3cooh") {
      return [
        {
          id: "ar1-ch-s1",
          timeSeconds: 0,
          label: { id: "1. Tersebar Merata di Air", en: "1. Evenly Dispersed in Water" },
          description: {
            id: "Molekul CH₃COOH dan H₂O tersebar merata dengan gerak acak di dalam gelas.",
            en: "CH₃COOH and H₂O molecules are evenly dispersed with random motion inside the beaker.",
          },
          cameraOrbit: "0deg 74deg 0.72m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Zoom Larutan", en: "Zoom Solution" },
        },
        {
          id: "ar1-ch-s2",
          timeSeconds: 4.5,
          label: { id: "2. Ionisasi Sebagian (⇌)", en: "2. Partial Ionization (⇌)" },
          description: {
            id: "Mayoritas molekul CH₃COOH tetap utuh; hanya sedikit yang mentransfer H⁺ ke H₂O menjadi [H₃O]⁺ + [CH₃COO]⁻.",
            en: "Most CH₃COOH molecules stay intact; only a small pair transfers H⁺ to H₂O forming [H₃O]⁺ + [CH₃COO]⁻.",
          },
          cameraOrbit: "6deg 76deg 0.44m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Zoom Ionisasi", en: "Zoom Ionization" },
        },
        {
          id: "ar1-ch-s3",
          timeSeconds: 12,
          label: {
            id: ar1SwitchOn ? "3. Saklar ON · Kesetimbangan & Lampu Redup" : "3. Saklar OFF · Kesetimbangan Acak",
            en: ar1SwitchOn ? "3. Switch ON · Equilibrium & Dim Bulb" : "3. Switch OFF · Random Equilibrium",
          },
          description: {
            id: ar1SwitchOn
              ? "Jumlah ion sedikit dalam kesetimbangan bolak-balik (⇌) menghasilkan arus lemah → bohlam menyala redup."
              : "Saklar masih mati: kesetimbangan transfer H⁺ tetap berlangsung acak dan lampu tetap padam.",
            en: ar1SwitchOn
              ? "Few ions in reversible equilibrium (⇌) conduct weak current → bulb glows dimly."
              : "Switch is OFF: reversible H⁺ transfer continues randomly and bulb stays off.",
          },
          cameraOrbit: "0deg 74deg 0.70m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Kesetimbangan ⇌", en: "Equilibrium ⇌" },
        },
      ];
    }
    if (moduleData.id === "ar2" && ar2AcidMode === "ch3cooh") {
      return [
        {
          id: "ar2-ch-s1",
          timeSeconds: 0.5,
          label: { id: "1. H₂O Mendekati CH₃COOH", en: "1. H₂O Approaches CH₃COOH" },
          description: {
            id: "H₂O dari kanan mendekati CH₃COOH sementara H tetap berada di ikatan O–H asam.",
            en: "Right-side H₂O approaches CH₃COOH while H remains bonded to the acid.",
          },
        },
        {
          id: "ar2-ch-s2",
          timeSeconds: 10.5,
          label: { id: "2. Menempel & Transfer Maju →", en: "2. Contact & Forward Transfer →" },
          description: {
            id: "O milik H₂O menempel dulu ke H, lalu lepas membentuk [CH₃COO]⁻ dan [H₃O]⁺ berkurung siku.",
            en: "Water's O contacts H first, then releases to form bracketed [CH₃COO]⁻ and [H₃O]⁺.",
          },
        },
        {
          id: "ar2-ch-s3",
          timeSeconds: 19.0,
          label: { id: "3. Menempel & Reaksi Balik ← (⇌)", en: "3. Contact & Reverse Transfer ← (⇌)" },
          description: {
            id: "[H₃O]⁺ kembali menempel pada [CH₃COO]⁻ lalu melepas H membentuk ulang CH₃COOH + H₂O netral.",
            en: "[H₃O]⁺ re-contacts [CH₃COO]⁻ and transfers H back to reform neutral CH₃COOH + H₂O.",
          },
        },
      ];
    }
    if (moduleData.id === "ar3" && ar3AcidMode === "hno3") {
      return [
        {
          id: "ar3-hno3-s1",
          timeSeconds: 0,
          label: { id: "1. Gelembung CO₂ Makro", en: "1. Macro CO₂ Bubbles" },
          description: {
            id: "CaCO₃ + HNO₃ 0,1 M menghasilkan gelembung gas CO₂ sangat cepat dan melimpah.",
            en: "CaCO₃ + 0.1 M HNO₃ produces rapid, abundant CO₂ gas bubbles.",
          },
          cameraOrbit: "0deg 74deg 0.58m",
          cameraTarget: "0m 0.12m 0m",
          cameraLabel: { id: "Tabung Makro", en: "Macro Tube" },
        },
        {
          id: "ar3-hno3-s2",
          timeSeconds: 10.0,
          label: { id: "2. [HCO₃]⁻ → H₂CO₃ & Hidrasi Ca²⁺", en: "2. [HCO₃]⁻ → H₂CO₃ & Ca²⁺ Hydration" },
          description: {
            id: "2 [H₃O]⁺ menyerang O pada [CO₃]²⁻ via [HCO₃]⁻ → H₂CO₃; H₂O (sisi O) mengelilingi dan membawa Ca²⁺ lepas.",
            en: "Two [H₃O]⁺ attack [CO₃]²⁻ oxygens via [HCO₃]⁻ → H₂CO₃; H₂O (O-side) surrounds and carries Ca²⁺ away.",
          },
          cameraOrbit: "0deg 72deg 0.36m",
          cameraTarget: "0m 0.068m 0m",
          cameraLabel: { id: "Zoom Reaksi Permukaan", en: "Zoom Surface Reaction" },
        },
        {
          id: "ar3-hno3-s3",
          timeSeconds: 19.5,
          label: { id: "3. Habis Terkikis → 4 CO₂↑ & Ca²⁺ Terhidrasi", en: "3. Fully Eroded → 4 CO₂↑ & Hydrated Ca²⁺" },
          description: {
            id: "Keempat unit kristal terurai menjadi H₂O(l) dan 4 gas CO₂(g)↑; 4 Ca²⁺ terhidrasi & 8 [NO₃]⁻ bebas di larutan.",
            en: "All 4 crystal units decompose into H₂O(l) and 4 rising CO₂(g)↑; 4 hydrated Ca²⁺ & 8 [NO₃]⁻ move freely.",
          },
          cameraOrbit: "0deg 74deg 0.58m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Produk & 4 CO₂↑", en: "Products & 4 CO₂↑" },
        },
      ];
    }
    if (moduleData.id === "ar3" && ar3AcidMode === "ch3cooh") {
      return [
        {
          id: "ar3-ch-s1",
          timeSeconds: 0,
          label: { id: "1. Gelembung CO₂ Makro", en: "1. Macro CO₂ Bubbles" },
          description: {
            id: "CaCO₃ + CH₃COOH 0,1 M menghasilkan gelembung gas CO₂ lebih sedikit dan lambat.",
            en: "CaCO₃ + 0.1 M CH₃COOH produces fewer, slower CO₂ gas bubbles.",
          },
          cameraOrbit: "0deg 74deg 0.58m",
          cameraTarget: "0m 0.12m 0m",
          cameraLabel: { id: "Tabung Makro", en: "Macro Tube" },
        },
        {
          id: "ar3-ch-s2",
          timeSeconds: 15.0,
          label: { id: "2. Protonasi Lambat & 4 CH₃COOH Utuh", en: "2. Slow Protonation & 4 Intact CH₃COOH" },
          description: {
            id: "4 molekul CH₃COOH tetap utuh; 2 [H₃O]⁺ bereaksi lambat via [HCO₃]⁻ → H₂CO₃ sementara 3/4 kristal masih utuh.",
            en: "4 CH₃COOH molecules stay intact; 2 [H₃O]⁺ react slowly via [HCO₃]⁻ → H₂CO₃ while 3/4 of the crystal remains solid.",
          },
          cameraOrbit: "0deg 72deg 0.36m",
          cameraTarget: "0m 0.068m 0m",
          cameraLabel: { id: "Zoom Reaksi Permukaan", en: "Zoom Surface Reaction" },
        },
        {
          id: "ar3-ch-s3",
          timeSeconds: 18.5,
          label: { id: "3. Baru 1 CO₂↑ & 3/4 Kristal Utuh", en: "3. Only 1 CO₂↑ & 3/4 Crystal Intact" },
          description: {
            id: "H₂CO₃ terurai menjadi 1 H₂O dan 1 gas CO₂↑; 1 Ca²⁺ terhidrasi & 2 [CH₃COO]⁻ larut bebas.",
            en: "H₂CO₃ splits into 1 H₂O and 1 rising CO₂↑; 1 hydrated Ca²⁺ & 2 [CH₃COO]⁻ move freely.",
          },
          cameraOrbit: "0deg 74deg 0.58m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Produk & 1 CO₂↑", en: "Products & 1 CO₂↑" },
        },
      ];
    }
    if (moduleData.id === "ar4" && ar4ViewMode === "single") {
      return [
        {
          id: "ar4-single-s1",
          timeSeconds: 0,
          label: { id: "1. Pasangan Asal & Pendekatan", en: "1. Origin Pairs & Approach" },
          description: {
            id: "Kiri (HNO₃): [H₃O]⁺ atas & [NO₃]⁻ bawah. Kanan (NaOH): [OH]⁻ atas & Na⁺ bawah. Pasangan atas mulai mendekat.",
            en: "Left (HNO₃): [H₃O]⁺ top & [NO₃]⁻ bottom. Right (NaOH): [OH]⁻ top & Na⁺ bottom. Top pair approaches.",
          },
          cameraOrbit: "0deg 74deg 0.42m",
          cameraTarget: "0m 0.095m 0m",
          cameraLabel: { id: "Reaktan", en: "Reactants" },
        },
        {
          id: "ar4-single-s2",
          timeSeconds: 5.5,
          label: { id: "2. Kontak O–H & Transfer Proton Kontinu", en: "2. O–H Contact & Smooth Proton Transfer" },
          description: {
            id: "Atom O dari [OH]⁻ membentuk jembatan ikatan dengan H putih [H₃O]⁺, lalu proton meluncur halus ke [OH]⁻ sambil melenturkan sudut ikatan.",
            en: "Oxygen of [OH]⁻ forms a bridge with white H of [H₃O]⁺; the proton glides smoothly across as both geometries relax.",
          },
          cameraOrbit: "0deg 74deg 0.34m",
          cameraTarget: "0m 0.130m 0m",
          cameraLabel: { id: "Zoom Transfer Proton", en: "Zoom Proton Transfer" },
        },
        {
          id: "ar4-single-s3",
          timeSeconds: 11.5,
          label: { id: "3. 2 H₂O Netral & Ion Penonton Bebas", en: "3. 2 Neutral H₂O & Free Spectators" },
          description: {
            id: "Langsung terbentuk 2 molekul H₂O netral. Di bawah, [NO₃]⁻ & Na⁺ tetap bergerak bebas tanpa berikatan.",
            en: "Two neutral H₂O molecules form immediately. Below, [NO₃]⁻ & Na⁺ move freely without bonding.",
          },
          cameraOrbit: "0deg 74deg 0.42m",
          cameraTarget: "0m 0.095m 0m",
          cameraLabel: { id: "Produk & Spektator", en: "Products & Spectators" },
        },
      ];
    }
    return moduleData.stages;
  })();

  // Determine which stage is currently active
  const activeStageIndex = activeStages.reduce((acc, st, idx) => {
    return currentTime >= st.timeSeconds ? idx : acc;
  }, 0);

  // Live ion-pair counter & bulb intensity for AR 1 (8 molecules per beaker + Switch OFF/ON!)
  const ar1Metrics = (() => {
    if (moduleData.id !== "ar1") return null;
    const t = currentTime;

    if (ar1AcidMode === "hno3") {
      const strongIonTimes = Array.from({ length: 8 }, (_, i) => (52 + i * 12) / SIM_FPS);
      const strongPairs = strongIonTimes.filter((st) => t >= st).length;
      return {
        mode: "hno3" as const,
        total: 8,
        strongPairs,
        weakPairs: 0,
        strongBulbPct: ar1SwitchOn ? Math.round((strongPairs / 8) * 100) : 0,
        weakBulbPct: 0,
        inEquilibrium: false,
      };
    }

    if (ar1AcidMode === "ch3cooh") {
      const weakEvents: [number, number][] = [
        [56 / SIM_FPS, 1],
        [68 / SIM_FPS, 2],
        [176 / SIM_FPS, 1],
        [224 / SIM_FPS, 2],
        [288 / SIM_FPS, 1],
        [324 / SIM_FPS, 2],
      ];
      let weakPairs = 0;
      for (const [et, count] of weakEvents) {
        if (t >= et) weakPairs = count;
      }
      return {
        mode: "ch3cooh" as const,
        total: 8,
        strongPairs: 0,
        weakPairs,
        strongBulbPct: 0,
        weakBulbPct: ar1SwitchOn ? Math.round((weakPairs / 8) * 100) : 0,
        inEquilibrium: t >= 10.5,
      };
    }

    const strongIonTimes = Array.from({ length: 8 }, (_, i) => (80 + i * 12) / SIM_FPS);
    const weakEvents: [number, number][] = [
      [392 / SIM_FPS, 1],
      [404 / SIM_FPS, 2],
      [496 / SIM_FPS, 1],
      [540 / SIM_FPS, 2],
      [596 / SIM_FPS, 1],
      [632 / SIM_FPS, 2],
    ];
    const strongPairs = strongIonTimes.filter((st) => t >= st).length;
    let weakPairs = 0;
    for (const [et, count] of weakEvents) {
      if (t >= et) weakPairs = count;
    }
    return {
      mode: "both" as const,
      total: 8,
      strongPairs,
      weakPairs,
      strongBulbPct: ar1SwitchOn ? Math.round((strongPairs / 8) * 100) : 0,
      weakBulbPct: ar1SwitchOn ? Math.round((weakPairs / 8) * 100) : 0,
      inEquilibrium: t >= 30,
    };
  })();

  // Live kinetics counter for AR 3 (4 waves in HNO3 vs 1 slow wave in CH3COOH @ 16fps)
  const ar3Metrics = (() => {
    if (moduleData.id !== "ar3") return null;
    const t = currentTime;
    const strongProtTimes = [164, 202, 248, 294].map((f) => f / SIM_FPS);
    const strongCo2Times = [178, 216, 262, 308].map((f) => f / SIM_FPS);
    const weakProtTime = 248 / SIM_FPS;
    const weakCo2Time = 278 / SIM_FPS;

    const strongEroded = strongProtTimes.filter((pt) => t >= pt).length;
    const strongCo2 = strongCo2Times.filter((ct) => t >= ct).length;
    const strongHFree = Math.max(0, 8 - strongEroded * 2);

    const weakEroded = t >= weakProtTime ? 1 : 0;
    const weakCo2 = t >= weakCo2Time ? 1 : 0;
    const weakHFree = Math.max(0, 2 - weakEroded * 2);

    return {
      strongEroded,
      strongCo2,
      strongHFree,
      strongPct: Math.round((strongEroded / 4) * 100),
      weakEroded,
      weakCo2,
      weakHFree,
      weakPct: Math.round((weakEroded / 4) * 100),
    };
  })();

  // Live species counts for AR 4 (5 H3O+, 5 NO3-, 8 Na+/OH- in burette lowering 8->3->1 @ 16fps = 42s)
  // Charge-balance invariant at every t: (h3o + na) - (no3 + oh) === 0
  const ar4Metrics = (() => {
    if (moduleData.id !== "ar4") return null;
    const t = currentTime;
    const dropTimes = [172, 208, 244, 280, 316, 484, 520].map((f) => f / SIM_FPS);
    const reactTimes = [196, 232, 268, 304, 340].map((f) => f / SIM_FPS);
    const na = dropTimes.filter((et) => t >= et).length;
    const buretteRemaining = 8 - na;
    const done = reactTimes.filter((rt) => t >= rt).length;
    const h3o = 5 - done;
    const oh = na - done;
    const h2o = done * 2;
    const no3 = 5;

    if (t < 10.5) {
      return { stage: "A", colorLabel: { id: "Kuning Murni (pH ≈ 1)", en: "Pure Yellow (pH ≈ 1)" }, badgeClass: "bg-amber-100 text-amber-900", h3o, oh, h2o, na, no3, buretteRemaining, ind: "HIn⁻ (100%)" };
    }
    if (t < 22.5) {
      const nearEq = t >= 316 / SIM_FPS;
      return {
        stage: "B",
        colorLabel: nearEq
          ? { id: "Lonjakan Sigmoidal → Hijau", en: "Sigmoidal Jump → Green" }
          : { id: "Tetap Kuning (pH ≈ 1–2)", en: "Still Yellow (pH ≈ 1–2)" },
        badgeClass: nearEq ? "bg-lime-100 text-lime-900" : "bg-amber-100 text-amber-900",
        h3o,
        oh,
        h2o,
        na,
        no3,
        buretteRemaining,
        ind: "HIn⁻",
      };
    }
    if (t < 30.25) {
      return { stage: "C", colorLabel: { id: "Hijau (Ekuivalen, pH ≈ 7)", en: "Green (Equivalence, pH ≈ 7)" }, badgeClass: "bg-emerald-100 text-emerald-900", h3o, oh, h2o, na, no3, buretteRemaining, ind: "HIn⁻ : In²⁻ (1:1)" };
    }
    const isBlueInOnly = t >= 524 / SIM_FPS;
    return {
      stage: "D",
      colorLabel: isBlueInOnly
        ? { id: "Biru (Basa Berlebih, pH > 7,6)", en: "Blue (Excess Base, pH > 7.6)" }
        : { id: "Hijau → Biru (Tetes Basa)", en: "Green → Blue (Base Drop)" },
      badgeClass: isBlueInOnly ? "bg-blue-100 text-blue-900" : "bg-teal-100 text-teal-900",
      h3o,
      oh,
      h2o,
      na,
      no3,
      buretteRemaining,
      ind: isBlueInOnly ? (lang === "id" ? "In²⁻ (Biru)" : "In²⁻ (Blue)") : "HIn⁻ : In²⁻ (1:1)",
    };
  })();

  return (
    <div className="@container min-w-0 space-y-3 sm:space-y-4">
      <div
        ref={stageContainerRef}
        className={`w-full min-w-0 max-w-full select-none overflow-hidden border border-[#d5e2df] bg-gradient-to-b from-[#eaf4f2] to-[#f8fbfa] shadow-sm ${
          isFullscreen
            ? "fixed inset-0 z-50 h-dvh w-screen rounded-none"
            : "relative h-[min(370px,62dvh)] rounded-2xl sm:h-[min(440px,68dvh)] lg:h-[min(460px,72dvh)]"
        }`}
      >
        {/* Webcam fallback video layer behind model-viewer */}
        {cameraMode && (
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className="absolute inset-0 h-full w-full object-cover"
          />
        )}

        {/* Top overlay bar: compact module badge + single-row camera/view actions */}
        <div
          className={`pointer-events-none absolute z-10 flex items-center justify-between gap-2 ${
            isFullscreen
              ? "inset-x-[max(0.75rem,env(safe-area-inset-left))] top-[max(0.75rem,env(safe-area-inset-top))]"
              : "inset-x-3 top-3"
          }`}
        >
          <div className="pointer-events-auto inline-flex shrink-0 items-center gap-1.5 rounded-full border border-[#d5e2df] bg-white/90 px-2.5 py-1 text-xs font-bold text-[#102a24] shadow-sm backdrop-blur">
            <span className="inline-block h-2 w-2 rounded-full bg-[#0d6e5c]" aria-hidden="true" />
            <span>{moduleData.code}</span>
          </div>

          <div className="pointer-events-auto flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              onClick={handleZoomIn}
              title={lang === "id" ? "Perbesar" : "Zoom In"}
              className="compact-pill inline-flex h-11 w-11 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white md:h-10 md:w-10"
              aria-label={lang === "id" ? "Perbesar model" : "Zoom in model"}
            >
              <ZoomIn className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={handleResetCamera}
              title={lang === "id" ? "Reset Kamera" : "Reset Camera"}
              className="compact-pill inline-flex h-11 w-11 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white md:h-10 md:w-10"
              aria-label={lang === "id" ? "Reset kamera" : "Reset camera"}
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={toggleFullscreen}
              aria-label={
                isFullscreen
                  ? lang === "id"
                    ? "Keluar layar penuh"
                    : "Exit fullscreen"
                  : lang === "id"
                    ? "Layar penuh"
                    : "Fullscreen"
              }
              className="compact-pill inline-flex h-11 w-11 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white md:h-10 md:w-10"
            >
              {isFullscreen ? (
                <Minimize2 className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Maximize2 className="h-4 w-4" aria-hidden="true" />
              )}
            </button>
          </div>
        </div>

        {/* Camera fallback disclaimer banner */}
        {cameraMode && (
          <div className="pointer-events-none absolute inset-x-3 bottom-16 z-10 flex justify-center">
            <p className="rounded-full bg-black/65 px-3 py-1 text-center text-[11px] text-white backdrop-blur">
              {lang === "id"
                ? "Mode Kamera aktif — model melayang di depan kamera (fallback HP tanpa ARCore)."
                : "Camera Mode active — 3D overlay fallback for devices without ARCore/WebXR."}
            </p>
          </div>
        )}

        {/* 3D WebAR Canvas */}
        {mvReady ? (
          <model-viewer
            ref={(node) => {
              viewerRef.current = node;
            }}
            className="absolute inset-0 h-full w-full"
            style={{ width: "100%", height: "100%" }}
            src={activeGlbSrc}
            ios-src={activeUsdzSrc}
            alt={moduleData.title[lang]}
            ar
            ar-modes="webxr scene-viewer quick-look"
            ar-scale="auto"
            loading="eager"
            reveal="auto"
            environment-image="neutral"
            camera-controls
            disable-zoom
            min-camera-orbit="auto auto 0.1m"
            max-camera-orbit="auto auto 2.6m"
            interaction-prompt="none"
            autoplay
            shadow-intensity="1"
            exposure="1.05"
            camera-orbit={defaultCameraOrbit}
            camera-target={defaultCameraTarget}
            touch-action="pan-y"
          >
            {/* Suppress model-viewer's built-in AR button so our custom Android/iOS Quick Look CTA handles activation cleanly */}
            <button
              slot="ar-button"
              type="button"
              className="hidden"
              aria-hidden="true"
              tabIndex={-1}
            />
            {moduleData.id === "ar1" && ar1Metrics && (
              <>
                {/* Dedicated single-beaker billboards (centered at x = 0) */}
                <div
                  key="hotspot-s1-elec-p"
                  slot="hotspot-s1-elec-p"
                  data-position="-0.074 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode !== "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-rose-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  +
                </div>
                <div
                  key="hotspot-s1-elec-n"
                  slot="hotspot-s1-elec-n"
                  data-position="0.074 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode !== "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-blue-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  −
                </div>
                <div
                  key="hotspot-s1-mol"
                  slot="hotspot-s1-mol"
                  data-position="0 0.115 0.098"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar1AcidMode !== "both" && currentTime < 3.2
                        ? "inline-block"
                        : "none",
                  }}
                  className={`pointer-events-none rounded-full border bg-white/95 px-2 py-0.5 text-[10px] font-bold shadow-sm ${
                    ar1AcidMode === "hno3"
                      ? "border-rose-200 text-rose-800"
                      : "border-emerald-200 text-emerald-800"
                  }`}
                >
                  {ar1AcidMode === "hno3"
                    ? lang === "id" ? "HNO₃ + H₂O" : "HNO₃ + H₂O"
                    : lang === "id" ? "CH₃COOH + H₂O" : "CH₃COOH + H₂O"}
                </div>
                <div
                  key="hotspot-s1-anion"
                  slot="hotspot-s1-anion"
                  data-position="-0.055 0.090 0.04"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar1AcidMode !== "both" && currentTime >= 3.2
                        ? "inline-block"
                        : "none",
                  }}
                  className={`pointer-events-none rounded-full border bg-white/95 px-2 py-0.5 text-[10px] font-bold shadow-sm ${
                    ar1AcidMode === "hno3"
                      ? "border-blue-200 text-blue-800"
                      : "border-slate-300 text-slate-800"
                  }`}
                >
                  {ar1AcidMode === "hno3" ? "[NO₃]⁻" : "[CH₃COO]⁻"}
                </div>
                <div
                  key="hotspot-s1-cation"
                  slot="hotspot-s1-cation"
                  data-position="0.055 0.100 0.04"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar1AcidMode !== "both" && currentTime >= 3.2
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  [H₃O]⁺
                </div>

                {/* Comparison 2-beaker billboards (both mode) */}
                <div
                  slot="hotspot-elec-lp"
                  data-position="-0.229 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-rose-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  +
                </div>
                <div
                  slot="hotspot-elec-ln"
                  data-position="-0.081 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-blue-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  −
                </div>
                <div
                  slot="hotspot-elec-rp"
                  data-position="0.081 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-rose-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  +
                </div>
                <div
                  slot="hotspot-elec-rn"
                  data-position="0.229 0.200 0"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full bg-blue-600/90 px-1.5 py-0.5 text-[10px] font-bold text-white shadow"
                >
                  −
                </div>

                {/* Molecule / Charge billboards (distinct keys + display toggle so model-viewer keeps all slots mounted) */}
                <div
                  key="hotspot-mol-left"
                  slot="hotspot-mol-left"
                  data-position="-0.155 0.115 0.098"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime < 5.0 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-rose-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-rose-800 shadow-sm"
                >
                  HNO₃ + H₂O
                </div>
                <div
                  key="hotspot-mol-right"
                  slot="hotspot-mol-right"
                  data-position="0.155 0.115 0.098"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime < 24.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-emerald-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-emerald-800 shadow-sm"
                >
                  CH₃COOH + H₂O
                </div>
                <div
                  key="hotspot-charge-no3"
                  slot="hotspot-charge-no3"
                  data-position="-0.205 0.090 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 5.0 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-blue-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-blue-800 shadow-sm"
                >
                  [NO₃]⁻
                </div>
                <div
                  key="hotspot-charge-hl"
                  slot="hotspot-charge-hl"
                  data-position="-0.105 0.100 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 5.0 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  [H₃O]⁺
                </div>
                <div
                  key="hotspot-charge-ac"
                  slot="hotspot-charge-ac"
                  data-position="0.105 0.090 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 24.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  [CH₃COO]⁻
                </div>
                <div
                  key="hotspot-charge-hr"
                  slot="hotspot-charge-hr"
                  data-position="0.205 0.100 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 24.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  [H₃O]⁺
                </div>
              </>
            )}

            {moduleData.id === "ar2" && (
              <>
                <div
                  key="ar2-left"
                  slot="hotspot-ws-ar2-left"
                  data-position="-0.105 0.155 0"
                  data-normal="0 0 1"
                  className="pointer-events-none rounded-full border border-rose-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-rose-800 shadow-sm"
                >
                  {ar2AcidMode === "ch3cooh"
                    ? currentTime < 7.8 || currentTime >= 16.6
                      ? "CH₃COOH"
                      : "[CH₃COO]⁻"
                    : currentTime < 9.75
                      ? "HNO₃"
                      : "[NO₃]⁻"}
                </div>
                <div
                  key="ar2-right"
                  slot="hotspot-ws-ar2-right"
                  data-position="0.105 0.155 0"
                  data-normal="0 0 1"
                  className="pointer-events-none rounded-full border border-sky-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-sky-800 shadow-sm"
                >
                  {ar2AcidMode === "ch3cooh"
                    ? currentTime < 8.0 || currentTime >= 16.4
                      ? "H₂O"
                      : "[H₃O]⁺"
                    : currentTime < 9.75
                      ? "H₂O"
                      : "[H₃O]⁺"}
                </div>
              </>
            )}

            {moduleData.id === "ar3" && (
              <>
                <div
                  key="ar3-s-macro"
                  slot="hotspot-ar3-s-macro"
                  data-position="0 0.168 0.035"
                  data-normal="0 0 1"
                  style={{ display: ar3AcidMode !== "both" && currentTime < 8.0 ? "inline-block" : "none" }}
                  className={`pointer-events-none rounded-full border bg-white/95 px-2 py-0.5 text-[10px] font-bold shadow-sm ${
                    ar3AcidMode === "hno3"
                      ? "border-rose-200 text-rose-800"
                      : "border-emerald-200 text-emerald-800"
                  }`}
                >
                  {ar3AcidMode === "hno3"
                    ? lang === "id" ? "CaCO₃ + HNO₃ (Gelembung Cepat)" : "CaCO₃ + HNO₃ (Fast Bubbles)"
                    : lang === "id" ? "CaCO₃ + CH₃COOH (Gelembung Lambat)" : "CaCO₃ + CH₃COOH (Slow Bubbles)"}
                </div>
                <div
                  key="ar3-s-solid"
                  slot="hotspot-ar3-s-solid"
                  data-position="0 0.025 0.045"
                  data-normal="0 0 1"
                  style={{ display: ar3AcidMode !== "both" && currentTime >= 8.2 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  {lang === "id" ? "Kisi CaCO₃(s) (terkikis dari atas)" : "CaCO₃(s) lattice (erodes from top)"}
                </div>
                <div
                  key="ar3-s-h2co3"
                  slot="hotspot-ar3-s-h2co3"
                  data-position="0.018 0.068 0.032"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar3AcidMode !== "both" &&
                      ((ar3AcidMode === "hno3" &&
                        ((currentTime >= 148 / SIM_FPS && currentTime < 178 / SIM_FPS) ||
                          (currentTime >= 186 / SIM_FPS && currentTime < 216 / SIM_FPS) ||
                          (currentTime >= 232 / SIM_FPS && currentTime < 262 / SIM_FPS) ||
                          (currentTime >= 278 / SIM_FPS && currentTime < 308 / SIM_FPS))) ||
                        (ar3AcidMode === "ch3cooh" && currentTime >= 206 / SIM_FPS && currentTime < 278 / SIM_FPS))
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-900 shadow-sm"
                >
                  [HCO₃]⁻ → H₂CO₃
                </div>
                {/* Side-by-side comparison labels (both mode) so fast vs slow contrast is unmistakable! */}
                <div
                  key="ar3-both-left"
                  slot="hotspot-ar3-both-left"
                  data-position={currentTime < 8.0 ? "-0.065 0.176 0.03" : "-0.165 0.245 0.03"}
                  data-normal="0 0 1"
                  style={{ display: ar3AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-rose-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-rose-800 shadow-sm"
                >
                  {currentTime < 8.0
                    ? lang === "id" ? "HNO₃ (Cepat)" : "HNO₃ (Fast)"
                    : `HNO₃ · ${ar3Metrics?.strongCo2 ?? 0}/4 CO₂↑`}
                </div>
                <div
                  key="ar3-both-right"
                  slot="hotspot-ar3-both-right"
                  data-position={currentTime < 8.0 ? "0.065 0.176 0.03" : "0.165 0.245 0.03"}
                  data-normal="0 0 1"
                  style={{ display: ar3AcidMode === "both" ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-emerald-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-emerald-800 shadow-sm"
                >
                  {currentTime < 8.0
                    ? lang === "id" ? "CH₃COOH (Lambat)" : "CH₃COOH (Slow)"
                    : `CH₃COOH · ${ar3Metrics?.weakCo2 ?? 0}/4 CO₂↑`}
                </div>
                <div
                  key="ar3-s-co2"
                  slot="hotspot-ar3-s-co2"
                  data-position="-0.012 0.265 0.025"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar3AcidMode !== "both" &&
                      currentTime >= (ar3AcidMode === "hno3" ? 12.25 : 16.5)
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-slate-400 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-900 shadow-sm"
                >
                  CO₂(g) ↑
                </div>
                <div
                  key="ar3-s-ions"
                  slot="hotspot-ar3-s-ions"
                  data-position="0.062 0.150 0.04"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar3AcidMode !== "both" &&
                      currentTime >= (ar3AcidMode === "hno3" ? 12.25 : 16.5)
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-sky-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-sky-900 shadow-sm"
                >
                  {ar3AcidMode === "hno3"
                    ? "[Ca(H₂O)ₙ]²⁺ & [NO₃]⁻"
                    : "[Ca(H₂O)ₙ]²⁺ & [CH₃COO]⁻"}
                </div>
              </>
            )}
          </model-viewer>
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-[#4a6660]">
            {lang === "id" ? "Memuat penampil 3D WebAR..." : "Loading 3D WebAR viewer..."}
          </div>
        )}

        {/* Primary Launch AR CTA at bottom-right (safe-area aware when fullscreen) */}
        <div
          className={`pointer-events-none absolute z-10 flex items-center justify-end gap-2 sm:justify-between ${
            isFullscreen
              ? "inset-x-[max(0.75rem,env(safe-area-inset-left))] bottom-[max(0.75rem,env(safe-area-inset-bottom))]"
              : "inset-x-3 bottom-3"
          }`}
        >
          <span className="hidden rounded-lg bg-white/85 px-2.5 py-1 text-[11px] text-[#4a6660] backdrop-blur sm:inline-block">
            {lang === "id"
              ? "Seret untuk memutar · Cubit untuk zoom"
              : "Drag to orbit · Pinch to zoom"}
          </span>

          {isIOS ? (
            <a
              rel="ar"
              href={activeUsdzSrc}
              className="touch-target pointer-events-auto inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#0d6e5c] px-4 py-2 text-xs font-semibold whitespace-nowrap text-white shadow-md hover:bg-[#095446]"
            >
              {/* Apple iOS AR Quick Look requires an <img> child inside <a rel="ar"> */}
              <img
                src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
                alt=""
                aria-hidden="true"
                className="sr-only"
              />
              <Smartphone className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="sm:hidden">{lang === "id" ? "Lihat di AR" : "View in AR"}</span>
              <span className="hidden sm:inline">
                {lang === "id" ? "Lihat di AR (iOS Quick Look)" : "View in AR (iOS Quick Look)"}
              </span>
            </a>
          ) : (
            <button
              type="button"
              onClick={handleActivateAR}
              className="pointer-events-auto inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#0d6e5c] px-4 py-2 text-xs font-semibold whitespace-nowrap text-white shadow-md hover:bg-[#095446]"
            >
              <Smartphone className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="sm:hidden">{lang === "id" ? "Lihat di AR" : "View in AR"}</span>
              <span className="hidden sm:inline">
                {lang === "id" ? "Lihat di AR (Android / iOS)" : "View in AR (Android / iOS)"}
              </span>
            </button>
          )}
        </div>
      </div>

      {/* Primary Play / Pause & AR 1 Circuit Switch bar — placed directly below 3D AR canvas for instant access */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-2xl border border-[#d5e2df] bg-white p-2.5 shadow-sm sm:px-3.5">
        <button
          type="button"
          onClick={togglePlay}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#0d6e5c] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#095446]"
        >
          {isPlaying ? (
            <Pause className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Play className="h-4 w-4" aria-hidden="true" />
          )}
          <span>{isPlaying ? (lang === "id" ? "Jeda" : "Pause") : lang === "id" ? "Putar" : "Play"}</span>
        </button>

        <button
          type="button"
          onClick={replayAnimation}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#d5e2df] bg-[#f4f7f6] px-3 py-2 text-xs font-semibold text-[#102a24] transition hover:bg-[#e6f4f1]"
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{lang === "id" ? "Ulangi" : "Replay"}</span>
        </button>

        {moduleData.id === "ar1" && (
          <button
            type="button"
            onClick={() => {
              pendingSeekRef.current = 0;
              setCurrentTime(0);
              setAr1SwitchOn((prev) => !prev);
              setIsPlaying(true);
            }}
            aria-pressed={ar1SwitchOn}
            className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-bold shadow-xs transition ${
              ar1SwitchOn
                ? "border-emerald-600 bg-emerald-600 text-white hover:bg-emerald-700"
                : "border-rose-300 bg-rose-50 text-rose-900 hover:bg-rose-100"
            }`}
          >
            <Power className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              {ar1SwitchOn
                ? lang === "id" ? "Saklar: NYALA (ON)" : "Switch: ON"
                : lang === "id" ? "Saklar: MATI (OFF)" : "Switch: OFF"}
            </span>
          </button>
        )}

        <div className="flex min-w-[140px] flex-1 items-center">
          <label htmlFor="anim-scrubber" className="sr-only">
            {lang === "id" ? "Garis kemajuan animasi" : "Animation progress"}
          </label>
          <input
            id="anim-scrubber"
            type="range"
            min={0}
            max={duration}
            step={0.1}
            value={Math.min(currentTime, duration)}
            onChange={(e) => seekTo(Number(e.target.value))}
            className="h-10 w-full cursor-pointer accent-[#0d6e5c] md:h-7"
          />
        </div>
      </div>

      {modelError && (
        <div
          role="alert"
          className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-900"
        >
          {modelError}
        </div>
      )}

      {/* Viewer mode & camera mode bar (outside canvas so 3D view stays unobstructed) */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#d5e2df] bg-white p-2.5 shadow-sm sm:px-3">
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
          {moduleData.id === "ar1" && (
            <div
              role="group"
              aria-label={lang === "id" ? "Pilih reaksi asam AR 1" : "Select AR 1 acid reaction"}
              className="flex w-full flex-wrap items-center gap-1.5 sm:w-auto"
            >
              <button
                type="button"
                onClick={() => selectAr1Mode("hno3")}
                aria-pressed={ar1AcidMode === "hno3"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar1AcidMode === "hno3"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "1. Asam Kuat (HNO₃)" : "1. Strong Acid (HNO₃)"}
              </button>
              <button
                type="button"
                onClick={() => selectAr1Mode("ch3cooh")}
                aria-pressed={ar1AcidMode === "ch3cooh"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar1AcidMode === "ch3cooh"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "2. Asam Lemah (CH₃COOH)" : "2. Weak Acid (CH₃COOH)"}
              </button>
              <button
                type="button"
                onClick={() => selectAr1Mode("both")}
                aria-pressed={ar1AcidMode === "both"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar1AcidMode === "both"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "Bandingkan 2 Gelas" : "Compare 2 Beakers"}
              </button>
            </div>
          )}

          {moduleData.id === "ar2" && (
            <div
              role="group"
              aria-label={lang === "id" ? "Pilih asam Brønsted–Lowry" : "Select Brønsted–Lowry acid"}
              className="flex flex-wrap items-center gap-1.5"
            >
              <button
                type="button"
                onClick={() => {
                  pendingSeekRef.current = 0;
                  setAr2AcidMode("hno3");
                  onAr2AcidChange?.("hno3");
                }}
                aria-pressed={ar2AcidMode === "hno3"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar2AcidMode === "hno3"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                HNO₃ + H₂O
              </button>
              <button
                type="button"
                onClick={() => {
                  pendingSeekRef.current = 0;
                  setAr2AcidMode("ch3cooh");
                  onAr2AcidChange?.("ch3cooh");
                }}
                aria-pressed={ar2AcidMode === "ch3cooh"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar2AcidMode === "ch3cooh"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                CH₃COOH + H₂O (⇌)
              </button>
            </div>
          )}

          {moduleData.id === "ar3" && (
            <div
              role="group"
              aria-label={lang === "id" ? "Pilih reaksi CaCO₃ AR 3" : "Select AR 3 CaCO₃ reaction"}
              className="flex w-full flex-wrap items-center gap-1.5 sm:w-auto"
            >
              <button
                type="button"
                onClick={() => selectAr3Mode("hno3")}
                aria-pressed={ar3AcidMode === "hno3"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar3AcidMode === "hno3"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "1. CaCO₃ + HNO₃" : "1. CaCO₃ + HNO₃"}
              </button>
              <button
                type="button"
                onClick={() => selectAr3Mode("ch3cooh")}
                aria-pressed={ar3AcidMode === "ch3cooh"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar3AcidMode === "ch3cooh"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "2. CaCO₃ + CH₃COOH" : "2. CaCO₃ + CH₃COOH"}
              </button>
              <button
                type="button"
                onClick={() => selectAr3Mode("both")}
                aria-pressed={ar3AcidMode === "both"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar3AcidMode === "both"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "Bandingkan 2 Tabung" : "Compare 2 Tubes"}
              </button>
            </div>
          )}

          {moduleData.id === "ar4" && (
            <div
              role="group"
              aria-label={lang === "id" ? "Mode tampilan titrasi" : "Titration view mode"}
              className="flex flex-wrap items-center gap-1.5"
            >
              <button
                type="button"
                onClick={() => {
                  pendingSeekRef.current = 0;
                  setCurrentTime(0);
                  setDuration(42);
                  setAr4ViewMode("titration");
                  applyCameraPreset(
                    "full",
                    isCompactViewport ? "16deg 76deg 1.30m" : moduleData.cameraOrbit,
                    moduleData.cameraTarget
                  );
                }}
                aria-pressed={ar4ViewMode === "titration"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar4ViewMode === "titration"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "Simulasi Titrasi" : "Titration Sim"}
              </button>
              <button
                type="button"
                onClick={() => {
                  pendingSeekRef.current = 0;
                  setCurrentTime(0);
                  setDuration(21);
                  setAr4ViewMode("single");
                  applyCameraPreset(
                    "single-mech",
                    isCompactViewport ? "0deg 74deg 0.50m" : "0deg 74deg 0.42m",
                    "0m 0.095m 0m"
                  );
                }}
                aria-pressed={ar4ViewMode === "single"}
                className={`min-h-[40px] rounded-xl border px-3 py-2 text-xs font-semibold transition sm:rounded-full ${
                  ar4ViewMode === "single"
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-xs"
                    : "border-[#d5e2df] bg-[#f4f7f6] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {lang === "id" ? "Mekanisme 1 Molekul" : "Single Reaction"}
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={() => setCameraMode((v) => !v)}
            aria-pressed={cameraMode}
            className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-medium transition sm:rounded-full ${
              cameraMode
                ? "border-[#0d6e5c] bg-[#0d6e5c] text-white"
                : "border-[#d5e2df] bg-[#f8fbfa] text-[#102a24] hover:bg-[#e6f4f1]"
            }`}
          >
            {cameraMode ? (
              <CameraOff className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Camera className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            <span>{lang === "id" ? "Mode Kamera" : "Camera Mode"}</span>
          </button>
        </div>

        <span className="text-[11px] font-medium text-[#4a6660]">
          {lang === "id" ? "Pace tenang (perlahan)" : "Relaxed slow pace"}
        </span>
      </div>

      {moduleData.id === "ar2" && ar2AcidMode === "ch3cooh" && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 px-3.5 py-2 text-xs text-amber-950">
          <strong>{lang === "id" ? "Catatan CH₃COOH (⇌):" : "CH₃COOH (⇌) Note:"}</strong>{" "}
          {lang === "id"
            ? "Derajat ionisasi CH₃COOH 0,1 M sebenarnya hanya sekitar 1,3%. Tampilan 1 molekul ini adalah penyederhanaan ilustrasi agar mekanisme transfer proton terlihat jelas."
            : "Real 0.1 M CH₃COOH only ionizes ~1.3%. This 1-molecule reaction is a simplified illustration to clearly show the proton transfer mechanism."}
        </div>
      )}

      {moduleData.id === "ar4" && ar4ViewMode === "single" && (
        <div className="rounded-xl border border-sky-200 bg-sky-50 px-3.5 py-2.5 text-xs text-sky-950">
          <div className="font-bold">
            {lang === "id"
              ? "Mekanisme Reaksi Tunggal: HNO₃ + NaOH → NaNO₃ + H₂O"
              : "Single-Molecule Mechanism: HNO₃ + NaOH → NaNO₃ + H₂O"}
          </div>
          <p className="mt-1">
            {lang === "id"
              ? "Kiri (asal HNO₃): [H₃O]⁺ (atas) & [NO₃]⁻ (bawah). Kanan (asal NaOH): [OH]⁻ (atas) & Na⁺ ungu (bawah). Saat bereaksi, atom O pada [OH]⁻ menempel pada H milik [H₃O]⁺ dan langsung membentuk 2 H₂O netral, sementara [NO₃]⁻ & Na⁺ tetap bebas sebagai ion penonton."
              : "Left (from HNO₃): [H₃O]⁺ (top) & [NO₃]⁻ (bottom). Right (from NaOH): [OH]⁻ (top) & violet Na⁺ (bottom). During reaction, [OH]⁻ oxygen contacts [H₃O]⁺ hydrogen to immediately form 2 neutral H₂O molecules while [NO₃]⁻ & Na⁺ drift freely as spectator ions."}
          </p>
        </div>
      )}

      {cameraError && (
        <div
          role="alert"
          className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs text-amber-900"
        >
          {cameraError}
        </div>
      )}

      {/* Live Web-Only Ion Pair Counter & Bulb Intensity HUD for AR 1 */}
      {ar1Metrics && (
        <div
          aria-live="polite"
          className="grid gap-2.5 sm:grid-cols-2"
        >
          <div
            className={`rounded-2xl border p-3 shadow-sm transition ${
              ar1AcidMode === "hno3"
                ? "border-rose-400 bg-rose-50/40 ring-1 ring-rose-300"
                : "border-rose-200 bg-white"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-bold text-rose-800">
                  {lang === "id" ? "AR 1A · HNO₃ (Asam Kuat)" : "AR 1A · HNO₃ (Strong Acid)"}
                </span>
                {ar1AcidMode === "hno3" && (
                  <span className="rounded-full bg-[#0d6e5c] px-2 py-0.5 text-[10px] font-bold text-white">
                    {lang === "id" ? "Aktif" : "Active"}
                  </span>
                )}
              </div>
              <span className="shrink-0 whitespace-nowrap rounded-full bg-rose-100 px-2 py-0.5 font-mono text-[11px] font-bold text-rose-900">
                {!ar1SwitchOn
                  ? lang === "id" ? "Saklar OFF · 0%" : "Switch OFF · 0%"
                  : ar1AcidMode === "ch3cooh"
                    ? lang === "id" ? "Bohlam: 100%" : "Bulb: 100%"
                    : lang === "id" ? `Bohlam: ${ar1Metrics.strongBulbPct}%` : `Bulb: ${ar1Metrics.strongBulbPct}%`}
              </span>
            </div>
            {ar1AcidMode === "ch3cooh" ? (
              <p className="mt-1.5 text-xs text-[#4a6660]">
                {lang === "id"
                  ? "Terionisasi sempurna (8/8 pasang [H₃O]⁺ + [NO₃]⁻) → lampu terang saat saklar ON."
                  : "Ionizes completely (8/8 [H₃O]⁺ + [NO₃]⁻ pairs) → bright bulb when switch is ON."}
              </p>
            ) : (
              <>
                <div className="mt-1.5 flex items-baseline justify-between">
                  <span className="text-xs text-[#4a6660]">
                    {lang === "id" ? "Pasangan ion [H₃O]⁺/[NO₃]⁻:" : "[H₃O]⁺/[NO₃]⁻ ion pairs:"}
                  </span>
                  <span className="font-mono text-base font-bold text-[#102a24]">
                    {ar1Metrics.strongPairs} / {ar1Metrics.total}
                  </span>
                </div>
                <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-rose-100">
                  <div
                    className="h-full bg-rose-600 transition-all duration-150"
                    style={{ width: `${ar1Metrics.strongBulbPct}%` }}
                  />
                </div>
              </>
            )}
            <button
              type="button"
              onClick={() => {
                if (ar1AcidMode !== "both") {
                  if (ar1AcidMode !== "hno3") {
                    selectAr1Mode("hno3");
                  } else {
                    replayAnimation();
                    applyCameraPreset("full", "0deg 74deg 0.72m", "0m 0.168m 0m");
                  }
                } else {
                  seekTo(0);
                  viewerRef.current?.play?.();
                  setIsPlaying(true);
                  applyCameraPreset("ar1-s1", "-8deg 76deg 0.46m", "-0.155m 0.12m 0m");
                }
              }}
              className="mt-2 inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-900 hover:bg-rose-100"
            >
              <Play className="h-3 w-3" aria-hidden="true" />
              <span>
                {ar1AcidMode === "ch3cooh"
                  ? lang === "id" ? "Buka AR Asam Kuat (HNO₃)" : "Open Strong Acid AR (HNO₃)"
                  : lang === "id" ? "Putar Gelas HNO₃" : "Play HNO₃"}
              </span>
            </button>
          </div>

          <div
            className={`rounded-2xl border p-3 shadow-sm transition ${
              ar1AcidMode === "ch3cooh"
                ? "border-emerald-500 bg-emerald-50/40 ring-1 ring-emerald-300"
                : "border-emerald-200 bg-white"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-bold text-emerald-800">
                  {lang === "id" ? "AR 1B · CH₃COOH (Asam Lemah)" : "AR 1B · CH₃COOH (Weak Acid)"}
                </span>
                {ar1AcidMode === "ch3cooh" && (
                  <span className="rounded-full bg-[#0d6e5c] px-2 py-0.5 text-[10px] font-bold text-white">
                    {lang === "id" ? "Aktif" : "Active"}
                  </span>
                )}
              </div>
              <span className="shrink-0 whitespace-nowrap rounded-full bg-emerald-100 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-900">
                {!ar1SwitchOn
                  ? lang === "id" ? "Saklar OFF · 0%" : "Switch OFF · 0%"
                  : ar1AcidMode === "hno3"
                    ? lang === "id" ? "Bohlam: Redup" : "Bulb: Dim"
                    : lang === "id" ? `Bohlam: ${ar1Metrics.weakBulbPct}%` : `Bulb: ${ar1Metrics.weakBulbPct}%`}
              </span>
            </div>
            {ar1AcidMode === "hno3" ? (
              <p className="mt-1.5 text-xs text-[#4a6660]">
                {lang === "id"
                  ? "Terionisasi sebagian (~2/8 dalam kesetimbangan ⇌, mayoritas utuh) → lampu redup saat saklar ON."
                  : "Ionizes partially (~2/8 in ⇌ equilibrium, mostly intact) → dim bulb when switch is ON."}
              </p>
            ) : (
              <>
                <div className="mt-1.5 flex items-baseline justify-between gap-2">
                  <span className="text-xs text-[#4a6660]">
                    {lang === "id" ? "Pasangan ion [H₃O]⁺/[CH₃COO]⁻:" : "[H₃O]⁺/[CH₃COO]⁻ ion pairs:"}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {ar1Metrics.inEquilibrium && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                        {lang === "id" ? "⇌ Kesetimbangan" : "⇌ Equilibrium"}
                      </span>
                    )}
                    <span className="font-mono text-base font-bold text-[#102a24]">
                      {ar1Metrics.weakPairs} / {ar1Metrics.total}
                    </span>
                  </div>
                </div>
                <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-emerald-100">
                  <div
                    className="h-full bg-emerald-600 transition-all duration-150"
                    style={{ width: `${ar1Metrics.weakBulbPct}%` }}
                  />
                </div>
              </>
            )}
            <button
              type="button"
              onClick={() => {
                if (ar1AcidMode !== "both") {
                  if (ar1AcidMode !== "ch3cooh") {
                    selectAr1Mode("ch3cooh");
                  } else {
                    replayAnimation();
                    applyCameraPreset("full", "0deg 74deg 0.72m", "0m 0.168m 0m");
                  }
                } else {
                  seekTo(21);
                  viewerRef.current?.play?.();
                  setIsPlaying(true);
                  applyCameraPreset("ar1-s2", "8deg 76deg 0.46m", "0.155m 0.12m 0m");
                }
              }}
              className="mt-2 inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-900 hover:bg-emerald-100"
            >
              <Play className="h-3 w-3" aria-hidden="true" />
              <span>
                {ar1AcidMode === "hno3"
                  ? lang === "id" ? "Buka AR Asam Lemah (CH₃COOH)" : "Open Weak Acid AR (CH₃COOH)"
                  : lang === "id" ? "Putar Gelas CH₃COOH" : "Play CH₃COOH"}
              </span>
            </button>
          </div>
        </div>
      )}

      {/* Live Reaction Selector & Phase HUD for AR 3 */}
      {moduleData.id === "ar3" && (
        <div
          aria-live="polite"
          className="grid gap-2.5 sm:grid-cols-2"
        >
          <div
            className={`rounded-2xl border p-3 shadow-sm transition ${
              ar3AcidMode === "hno3"
                ? "border-rose-400 bg-rose-50/40 ring-1 ring-rose-300"
                : "border-rose-200 bg-white"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-bold text-rose-800">
                  {lang === "id" ? "AR 3A · CaCO₃ + HNO₃ (Cepat)" : "AR 3A · CaCO₃ + HNO₃ (Fast)"}
                </span>
                {ar3AcidMode === "hno3" && (
                  <span className="rounded-full bg-[#0d6e5c] px-2 py-0.5 text-[10px] font-bold text-white">
                    {lang === "id" ? "Aktif" : "Active"}
                  </span>
                )}
              </div>
              <span className="shrink-0 rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-900">
                {currentTime < 8
                  ? lang === "id" ? "Tahap Makro" : "Macro Phase"
                  : lang === "id" ? "Tahap Molekuler" : "Molecular Phase"}
              </span>
            </div>
            <p className="mt-1.5 font-mono text-[11px] font-semibold text-[#102a24]">
              CaCO₃(s) + 2HNO₃(aq) → Ca(NO₃)₂(aq) + H₂O(l) + CO₂(g)↑
            </p>
            {ar3Metrics && (
              <div className="mt-2 space-y-1">
                <div className="flex items-center justify-between text-[11px] text-[#4a6660]">
                  <span>{lang === "id" ? "Kristal CaCO₃ terkikis:" : "CaCO₃ crystal eroded:"}</span>
                  <span className="font-mono font-bold text-rose-800">
                    {ar3Metrics.strongEroded}/4 · CO₂↑: {ar3Metrics.strongCo2} · [H₃O]⁺: {ar3Metrics.strongHFree}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-rose-100">
                  <div className="h-full bg-rose-600 transition-all duration-150" style={{ width: `${ar3Metrics.strongPct}%` }} />
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={() => {
                if (ar3AcidMode !== "hno3") {
                  selectAr3Mode("hno3");
                } else {
                  replayAnimation();
                  applyCameraPreset("full", "0deg 74deg 0.58m", "0m 0.12m 0m");
                }
              }}
              className="mt-2 inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-900 hover:bg-rose-100"
            >
              <Play className="h-3 w-3" aria-hidden="true" />
              <span>
                {ar3AcidMode === "hno3"
                  ? lang === "id" ? "Putar Ulang HNO₃" : "Replay HNO₃"
                  : lang === "id" ? "Buka AR CaCO₃ + HNO₃" : "Open CaCO₃ + HNO₃ AR"}
              </span>
            </button>
          </div>

          <div
            className={`rounded-2xl border p-3 shadow-sm transition ${
              ar3AcidMode === "ch3cooh"
                ? "border-emerald-500 bg-emerald-50/40 ring-1 ring-emerald-300"
                : "border-emerald-200 bg-white"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-bold text-emerald-800">
                  {lang === "id" ? "AR 3B · CaCO₃ + CH₃COOH (Lambat)" : "AR 3B · CaCO₃ + CH₃COOH (Slow)"}
                </span>
                {ar3AcidMode === "ch3cooh" && (
                  <span className="rounded-full bg-[#0d6e5c] px-2 py-0.5 text-[10px] font-bold text-white">
                    {lang === "id" ? "Aktif" : "Active"}
                  </span>
                )}
              </div>
              <span className="shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-900">
                {currentTime < 8
                  ? lang === "id" ? "Tahap Makro" : "Macro Phase"
                  : lang === "id" ? "Tahap Molekuler" : "Molecular Phase"}
              </span>
            </div>
            <p className="mt-1.5 font-mono text-[11px] font-semibold text-[#102a24]">
              CaCO₃(s) + 2CH₃COOH(aq) → Ca(CH₃COO)₂(aq) + H₂O(l) + CO₂(g)↑
            </p>
            {ar3Metrics && (
              <div className="mt-2 space-y-1">
                <div className="flex items-center justify-between text-[11px] text-[#4a6660]">
                  <span>{lang === "id" ? "Kristal CaCO₃ terkikis:" : "CaCO₃ crystal eroded:"}</span>
                  <span className="font-mono font-bold text-emerald-800">
                    {ar3Metrics.weakEroded}/4 · CO₂↑: {ar3Metrics.weakCo2} · [H₃O]⁺: {ar3Metrics.weakHFree}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-emerald-100">
                  <div className="h-full bg-emerald-600 transition-all duration-150" style={{ width: `${ar3Metrics.weakPct}%` }} />
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={() => {
                if (ar3AcidMode !== "ch3cooh") {
                  selectAr3Mode("ch3cooh");
                } else {
                  replayAnimation();
                  applyCameraPreset("full", "0deg 74deg 0.58m", "0m 0.12m 0m");
                }
              }}
              className="mt-2 inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-900 hover:bg-emerald-100"
            >
              <Play className="h-3 w-3" aria-hidden="true" />
              <span>
                {ar3AcidMode === "ch3cooh"
                  ? lang === "id" ? "Putar Ulang CH₃COOH" : "Replay CH₃COOH"
                  : lang === "id" ? "Buka AR CaCO₃ + CH₃COOH" : "Open CaCO₃ + CH₃COOH AR"}
              </span>
            </button>
          </div>
        </div>
      )}

      {/* Live Species Status HUD for AR 4 (Titration Simulation mode) */}
      {ar4Metrics && ar4ViewMode === "titration" && (
        <div
          aria-live="polite"
          className="rounded-2xl border border-[#d5e2df] bg-white p-3 shadow-sm"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold text-[#102a24]">
              {lang === "id"
                ? `Tahap ${ar4Metrics.stage} · Komposisi Spesies Gelas & Buret`
                : `Stage ${ar4Metrics.stage} · Flask & Burette Species Count`}
            </span>
            <div className="flex items-center gap-2">
              <span className="rounded-full border border-[#d5e2df] bg-[#f8fbfa] px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#102a24]">
                {lang === "id"
                  ? `Buret: Na⁺=${ar4Metrics.buretteRemaining}, [OH]⁻=${ar4Metrics.buretteRemaining}`
                  : `Burette: Na⁺=${ar4Metrics.buretteRemaining}, [OH]⁻=${ar4Metrics.buretteRemaining}`}
              </span>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${ar4Metrics.badgeClass}`}>
                {ar4Metrics.colorLabel[lang]}
              </span>
            </div>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs sm:grid-cols-5">
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-slate-800">[H₃O]⁺</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.h3o}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-red-700">[OH]⁻</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.oh}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-rose-700">{lang === "id" ? "H₂O (baru)" : "H₂O (new)"}</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.h2o}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-violet-700">Na⁺</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.na}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-sky-700">[NO₃]⁻</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.no3}</div>
            </div>
          </div>
        </div>
      )}

      {/* Per-Stage Camera Zoom Presets (when defined on stages) */}
      {activeStages.some((st) => st.cameraOrbit && st.cameraTarget) && (
        <div
          role="group"
          aria-label={lang === "id" ? "Preset kamera per tahap" : "Per-stage camera presets"}
          className="flex flex-wrap items-center gap-1.5 rounded-2xl border border-[#d5e2df] bg-white px-3 py-2 shadow-sm"
        >
          <span className="mr-1 text-[11px] font-bold tracking-wide text-[#4a6660] uppercase">
            {lang === "id" ? "Kamera:" : "Camera:"}
          </span>
          <button
            type="button"
            onClick={handleResetCamera}
            aria-pressed={activeCameraPreset === "full"}
            className={`min-h-[40px] rounded-full px-3 py-1.5 text-xs font-semibold transition ${
              activeCameraPreset === "full"
                ? "bg-[#0d6e5c] text-white"
                : "border border-[#d5e2df] bg-[#f8fbfa] text-[#102a24] hover:bg-[#e6f4f1]"
            }`}
          >
            {lang === "id" ? "Utuh" : "Full View"}
          </button>
          {activeStages.map((st) =>
            st.cameraOrbit && st.cameraTarget ? (
              <button
                key={`cam-${st.id}`}
                type="button"
                onClick={() => {
                  seekTo(st.timeSeconds);
                  applyCameraPreset(st.id, st.cameraOrbit!, st.cameraTarget!);
                }}
                aria-pressed={activeCameraPreset === st.id}
                className={`min-h-[40px] rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                  activeCameraPreset === st.id
                    ? "bg-[#0d6e5c] text-white"
                    : "border border-[#d5e2df] bg-[#f8fbfa] text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                {st.cameraLabel ? st.cameraLabel[lang] : st.label[lang]}
              </button>
            ) : null
          )}
        </div>
      )}

      {/* Clickable Process Stages ("Tahapan Proses") — ZERO numeric timestamps */}
      <div className="rounded-2xl border border-[#d5e2df] bg-white p-3.5 shadow-sm">
        <div
          className={`grid gap-2 ${
            activeStages.length === 4
              ? "grid-cols-1 sm:grid-cols-2 @[720px]:grid-cols-4"
              : "grid-cols-1 sm:grid-cols-2 @[640px]:grid-cols-3"
          }`}
        >
          {activeStages.map((stage, idx) => {
            const active = idx === activeStageIndex;
            return (
              <button
                key={stage.id}
                type="button"
                onClick={() => {
                  seekTo(stage.timeSeconds);
                  if (stage.cameraOrbit && stage.cameraTarget) {
                    applyCameraPreset(stage.id, stage.cameraOrbit, stage.cameraTarget);
                  }
                }}
                className={`rounded-xl border p-2.5 text-left transition ${
                  active
                    ? "border-[#0d6e5c] bg-[#e6f4f1]"
                    : "border-[#d5e2df] bg-[#f8fbfa] hover:bg-[#f4f7f6]"
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-xs font-bold text-[#0d6e5c]">
                    {stage.label[lang]}
                  </span>
                </div>
                <p className="mt-1 text-xs leading-snug text-[#4a6660]">
                  {stage.description[lang]}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Structure Legend (direct structure names, no per-atom breakdown) */}
      <div className="rounded-2xl border border-[#d5e2df] bg-white p-3.5 shadow-sm">
        <h3 className="text-xs font-bold tracking-wide text-[#4a6660] uppercase">
          {lang === "id" ? "Keterangan Struktur Molekul & Ion" : "Molecule & Ion Structure Legend"}
        </h3>
        <ul className="mt-2.5 grid grid-cols-1 gap-2.5 @[420px]:grid-cols-2 @[760px]:grid-cols-3">
          {moduleData.atomLegend.map((item) => (
            <li
              key={item.symbol}
              className="flex min-w-0 flex-wrap items-center gap-3 rounded-xl border border-[#d5e2df] bg-white p-2.5"
            >
              {hasStructureGlyph(item.symbol) ? (
                <span className="flex min-h-16 min-w-[5.5rem] shrink-0 items-center justify-center rounded-lg bg-[#f8fbfa] px-2 py-1">
                  <StructureGlyph symbol={item.symbol} />
                </span>
              ) : (
                <span
                  className="inline-block h-4 w-4 shrink-0 rounded-full border border-black/15"
                  style={{ backgroundColor: item.color }}
                  aria-hidden="true"
                />
              )}
              <span className="min-w-0">
                <span className="block text-sm font-bold text-[#102a24]">{item.symbol}</span>
                <span className="block text-xs leading-snug text-[#4a6660]">{item.label[lang]}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

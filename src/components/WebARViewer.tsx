"use client";

import { useEffect, useRef, useState } from "react";
import {
  Camera,
  CameraOff,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  Smartphone,
  ZoomIn,
} from "lucide-react";
import type { ChemistryModule, Lang, ProcessStage } from "@/data/modules";
import type { ModelViewerElement } from "@/types/model-viewer";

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
  const [ar2AcidMode, setAr2AcidMode] = useState<"hno3" | "ch3cooh">("hno3");
  const [ar3AcidMode, setAr3AcidMode] = useState<"hno3" | "ch3cooh" | "both">("both");
  const [ar4ViewMode, setAr4ViewMode] = useState<"titration" | "single">("titration");
  const [activeCameraPreset, setActiveCameraPreset] = useState<string>("full");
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
            ? "0deg 72deg 0.78m"
            : "0deg 72deg 0.62m"
          : moduleData.id === "ar4" && compact
            ? "16deg 76deg 1.30m"
            : moduleData.cameraOrbit;
    const initialTarget =
      moduleData.id === "ar1"
        ? "0m 0.168m 0m"
        : moduleData.id === "ar3"
          ? "0m 0.095m 0m"
          : moduleData.cameraTarget;
    const initialDuration =
      moduleData.id === "ar1" || moduleData.id === "ar3" ? 24 : moduleData.durationSeconds;

    setCurrentTime(0);
    setDuration(initialDuration);
    setIsPlaying(true);
    setAr1AcidMode("hno3");
    setAr2AcidMode("hno3");
    onAr2AcidChange?.("hno3");
    setAr3AcidMode("both");
    setAr4ViewMode("titration");
    setActiveCameraPreset("full");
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
  }, [mvReady, ar1AcidMode, ar2AcidMode, ar3AcidMode, ar4ViewMode, moduleData.id]);

  // Restore animation timestamp after switching sub-models
  useEffect(() => {
    const el = viewerRef.current;
    if (!el || !mvReady) return;
    const handleLoad = () => {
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
    el.addEventListener("load", handleLoad);
    return () => el.removeEventListener("load", handleLoad);
  }, [mvReady, ar1AcidMode, ar2AcidMode, ar3AcidMode, ar4ViewMode, moduleData.id]);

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

  // Listen for native fullscreen exit
  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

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

  const handleZoomIn = () => {
    const el = viewerRef.current;
    if (!el) return;
    // Gently narrow camera-orbit radius or field-of-view
    el.setAttribute("field-of-view", "28deg");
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
        return isCompactViewport ? "0deg 74deg 0.52m" : "0deg 74deg 0.44m";
      }
      return isCompactViewport ? "0deg 72deg 0.78m" : moduleData.cameraOrbit;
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
        ? "0m 0.095m 0m"
        : moduleData.id === "ar4" && ar4ViewMode === "single"
          ? "0m 0.095m 0m"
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
          ? "0deg 72deg 0.78m"
          : moduleData.cameraOrbit
        : isCompactViewport
          ? "0deg 74deg 0.52m"
          : "0deg 74deg 0.44m";
    const nextTarget = nextMode === "both" ? moduleData.cameraTarget : "0m 0.095m 0m";
    applyCameraPreset("full", nextOrbit, nextTarget);
  };

  const toggleFullscreen = async () => {
    const container = stageContainerRef.current;
    if (!container) return;
    if (!document.fullscreenElement) {
      try {
        await container.requestFullscreen();
      } catch {
        setIsFullscreen((prev) => !prev);
      }
    } else {
      await document.exitFullscreen();
    }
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

  const activeGlbSrc = (() => {
    if (moduleData.id === "ar1") {
      if (ar1AcidMode === "hno3") return "/models/ar1_hno3.glb";
      if (ar1AcidMode === "ch3cooh") return "/models/ar1_ch3cooh.glb";
      return moduleData.glbPath;
    }
    if (moduleData.id === "ar2" && ar2AcidMode === "ch3cooh") {
      return "/models/ar2_ch3cooh.glb";
    }
    if (moduleData.id === "ar3") {
      if (ar3AcidMode === "hno3") return "/models/ar3_hno3.glb";
      if (ar3AcidMode === "ch3cooh") return "/models/ar3_ch3cooh.glb";
      return moduleData.glbPath;
    }
    if (moduleData.id === "ar4" && ar4ViewMode === "single") {
      return "/models/ar4_single_mechanism.glb";
    }
    return moduleData.glbPath;
  })();

  const activeUsdzSrc = (() => {
    if (moduleData.id === "ar1") {
      if (ar1AcidMode === "hno3") return "/models/ar1_hno3.usdz";
      if (ar1AcidMode === "ch3cooh") return "/models/ar1_ch3cooh.usdz";
      return moduleData.usdzPath;
    }
    if (moduleData.id === "ar2" && ar2AcidMode === "ch3cooh") {
      return "/models/ar2_ch3cooh.usdz";
    }
    if (moduleData.id === "ar3") {
      if (ar3AcidMode === "hno3") return "/models/ar3_hno3.usdz";
      if (ar3AcidMode === "ch3cooh") return "/models/ar3_ch3cooh.usdz";
      return moduleData.usdzPath;
    }
    if (moduleData.id === "ar4" && ar4ViewMode === "single") {
      return "/models/ar4_single_mechanism.usdz";
    }
    return moduleData.usdzPath;
  })();

  const formatTime = (sec: number) => {
    const s = Math.max(0, Math.floor(sec));
    const mins = Math.floor(s / 60);
    const rem = s % 60;
    return `${mins}:${rem.toString().padStart(2, "0")}`;
  };

  // Process stages adapting cleanly for AR 1 sub-modes (dedicated single vs comparison)
  const activeStages: ProcessStage[] = (() => {
    if (moduleData.id === "ar1" && ar1AcidMode === "hno3") {
      return [
        {
          id: "ar1-hno3-s1",
          timeSeconds: 0,
          label: { id: "1. Masuk Air (0–5,5 dtk)", en: "1. Entering Water (0–5.5 s)" },
          description: {
            id: "10 molekul HNO₃ masuk ke air dengan gerak acak; bohlam masih mati (0%).",
            en: "10 HNO₃ molecules enter water with random motion; bulb stays off (0%).",
          },
          cameraOrbit: "0deg 74deg 0.72m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Zoom Masuk Air", en: "Zoom Entering" },
        },
        {
          id: "ar1-hno3-s2",
          timeSeconds: 5.5,
          label: { id: "2. Ionisasi Sempurna (5,5–12 dtk)", en: "2. Complete Ionization (5.5–12 s)" },
          description: {
            id: "Ke-10 molekul HNO₃ terionisasi bergantian menjadi 10 pasang H⁺ dan NO₃⁻ bebas.",
            en: "All 10 HNO₃ molecules ionize in turn into 10 free H⁺ and NO₃⁻ ion pairs.",
          },
          cameraOrbit: "-6deg 76deg 0.44m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Zoom Ionisasi", en: "Zoom Ionization" },
        },
        {
          id: "ar1-hno3-s3",
          timeSeconds: 13,
          label: { id: "3. Migrasi & Bohlam 100% (12–24 dtk)", en: "3. Migration & 100% Bulb (12–24 s)" },
          description: {
            id: "H⁺ menuju elektroda (−) dan NO₃⁻ menuju (+); 10 pasang ion menyalakan bohlam 100% terang.",
            en: "H⁺ migrates to (−) and NO₃⁻ to (+); 10 free pairs light the bulb at 100% brightness.",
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
          label: { id: "1. Masuk Air (0–5,5 dtk)", en: "1. Entering Water (0–5.5 s)" },
          description: {
            id: "10 molekul CH₃COOH masuk ke air dengan gerak acak; bohlam masih mati (0%).",
            en: "10 CH₃COOH molecules enter water with random motion; bulb stays off (0%).",
          },
          cameraOrbit: "0deg 74deg 0.72m",
          cameraTarget: "0m 0.168m 0m",
          cameraLabel: { id: "Zoom Masuk Air", en: "Zoom Entering" },
        },
        {
          id: "ar1-ch-s2",
          timeSeconds: 5.5,
          label: { id: "2. Ionisasi Sebagian (5,5–12 dtk)", en: "2. Partial Ionization (5.5–12 s)" },
          description: {
            id: "Pada laju animasi yang sama (0,5x standar), hanya 2 dari 10 molekul yang terionisasi; 8 lainnya tetap utuh.",
            en: "At the same animation pace (0.5x standard), only 2 out of 10 molecules ionize; 8 remain intact.",
          },
          cameraOrbit: "6deg 76deg 0.44m",
          cameraTarget: "0m 0.105m 0m",
          cameraLabel: { id: "Zoom Ionisasi", en: "Zoom Ionization" },
        },
        {
          id: "ar1-ch-s3",
          timeSeconds: 12,
          label: { id: "3. Kesetimbangan Dinamis ⇌ (12–24 dtk)", en: "3. Dynamic Equilibrium ⇌ (12–24 s)" },
          description: {
            id: "Ion sedikit (2/10, fluktuasi 1–3 dalam kesetimbangan ⇌) menghasilkan arus lemah → bohlam menyala redup (~20%).",
            en: "Few ions (2/10, fluctuating 1–3 in ⇌ equilibrium) carry weak current → bulb glows dimly (~20%).",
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
          label: { id: "1. Reaktan Mendekat (0–6 dtk)", en: "1. Reactants Approach (0–6 s)" },
          description: {
            id: "CH₃COOH (geometri RDKit) mendekati H₂O (104,5°).",
            en: "CH₃COOH (RDKit geometry) approaches bent H₂O (104.5°).",
          },
        },
        {
          id: "ar2-ch-s2",
          timeSeconds: 12.0,
          label: { id: "2. Transfer Maju → (6–17 dtk)", en: "2. Forward Transfer → (6–17 s)" },
          description: {
            id: "Proton H⁺ berpindah ke H₂O membentuk pasangan konjugat CH₃COO⁻ + H₃O⁺ sementara.",
            en: "Proton H⁺ transfers to H₂O forming conjugate pair CH₃COO⁻ + H₃O⁺ transiently.",
          },
        },
        {
          id: "ar2-ch-s3",
          timeSeconds: 19.5,
          label: { id: "3. Reaksi Balik ← (⇌ 17–24 dtk)", en: "3. Reverse Transfer ← (⇌ 17–24 s)" },
          description: {
            id: "Menunjukkan sifat asam lemah (⇌): H₃O⁺ mendonorkan kembali H⁺ ke CH₃COO⁻ membentuk ulang CH₃COOH + H₂O!",
            en: "Demonstrates weak-acid reversibility (⇌): H₃O⁺ donates H⁺ back to CH₃COO⁻, reforming intact CH₃COOH + H₂O!",
          },
        },
      ];
    }
    if (moduleData.id === "ar3" && ar3AcidMode === "hno3") {
      return [
        {
          id: "ar3-hno3-s1",
          timeSeconds: 0,
          label: { id: "1. Gelembung CO₂ Makro (0–8 dtk)", en: "1. Macro CO₂ Bubbles (0–8 s)" },
          description: {
            id: "0–8 dtk: CaCO₃ + HNO₃ 0,1 M menghasilkan gelembung gas CO₂ sangat cepat dan melimpah.",
            en: "0–8 s: CaCO₃ + 0.1 M HNO₃ produces rapid, abundant CO₂ gas bubbles.",
          },
          cameraOrbit: "0deg 74deg 0.44m",
          cameraTarget: "0m 0.095m 0m",
          cameraLabel: { id: "Tabung Makro", en: "Macro Tube" },
        },
        {
          id: "ar3-hno3-s2",
          timeSeconds: 9.8,
          label: { id: "2. Intermediat H₂CO₃ & Pengikisan (8–19 dtk)", en: "2. H₂CO₃ Intermediate & Erosion (8–19 s)" },
          description: {
            id: "2 H⁺ menempel ke permukaan CO₃²⁻ membentuk intermediat H₂CO₃ sementara Ca²⁺ lepas (4 gelombang cepat mengikis habis 4/4 kristal!).",
            en: "2 H⁺ attach to surface CO₃²⁻ forming unstable H₂CO₃ while Ca²⁺ detaches (4 rapid waves erode all 4/4 crystal units!).",
          },
          cameraOrbit: "0deg 72deg 0.36m",
          cameraTarget: "0m 0.068m 0m",
          cameraLabel: { id: "Zoom Intermediat H₂CO₃", en: "Zoom H₂CO₃ Intermediate" },
        },
        {
          id: "ar3-hno3-s3",
          timeSeconds: 19.5,
          label: { id: "3. Habis Terkikis → 4 CO₂↑ & 4 Ca²⁺ (19–24 dtk)", en: "3. Fully Eroded → 4 CO₂↑ & 4 Ca²⁺ (19–24 s)" },
          description: {
            id: "Keempat unit kristal CaCO₃ telah terurai menjadi 4 H₂O(l) dan 4 gas CO₂(g)↑ linear; 4 Ca²⁺ & 8 NO₃⁻ bebas bergerak di larutan.",
            en: "All 4 CaCO₃ crystal units have decomposed into 4 H₂O(l) and 4 rising linear CO₂(g)↑; 4 Ca²⁺ & 8 NO₃⁻ move freely in solution.",
          },
          cameraOrbit: "0deg 74deg 0.44m",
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
          label: { id: "1. Gelembung CO₂ Makro (0–8 dtk)", en: "1. Macro CO₂ Bubbles (0–8 s)" },
          description: {
            id: "0–8 dtk: CaCO₃ + CH₃COOH 0,1 M menghasilkan gelembung gas CO₂ lebih sedikit dan lambat.",
            en: "0–8 s: CaCO₃ + 0.1 M CH₃COOH produces fewer, slower CO₂ gas bubbles.",
          },
          cameraOrbit: "0deg 74deg 0.44m",
          cameraTarget: "0m 0.095m 0m",
          cameraLabel: { id: "Tabung Makro", en: "Macro Tube" },
        },
        {
          id: "ar3-ch-s2",
          timeSeconds: 16.0,
          label: { id: "2. Intermediat H₂CO₃ Lambat (8–17,2 dtk)", en: "2. Slow H₂CO₃ Intermediate (8–17.2 s)" },
          description: {
            id: "6 molekul CH₃COOH tetap utuh; 2 H⁺ lambat membentuk 1 intermediat H₂CO₃ sambil 1 Ca²⁺ lepas, sementara 3/4 (75%) kristal tetap utuh.",
            en: "6 CH₃COOH molecules stay intact; 2 H⁺ slowly form 1 H₂CO₃ intermediate as 1 Ca²⁺ detaches, while 3/4 (75%) of the crystal remains solid.",
          },
          cameraOrbit: "0deg 72deg 0.36m",
          cameraTarget: "0m 0.068m 0m",
          cameraLabel: { id: "Zoom Intermediat H₂CO₃", en: "Zoom H₂CO₃ Intermediate" },
        },
        {
          id: "ar3-ch-s3",
          timeSeconds: 18.5,
          label: { id: "3. Baru 1 CO₂↑ & 3/4 Kristal Utuh (17–24 dtk)", en: "3. Only 1 CO₂↑ & 3/4 Crystal Intact (17–24 s)" },
          description: {
            id: "H₂CO₃ terbelah menjadi 1 H₂O(l) dan 1 gas CO₂(g) naik; 1 Ca²⁺ & 2 CH₃COO⁻ larut bebas (laju jauh lebih lambat dibanding HNO₃).",
            en: "H₂CO₃ splits into 1 H₂O(l) and 1 rising CO₂(g); 1 Ca²⁺ & 2 CH₃COO⁻ move freely (much slower rate than HNO₃).",
          },
          cameraOrbit: "0deg 74deg 0.44m",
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
          label: { id: "1. Pendekatan Reaktan (0–5,5 dtk)", en: "1. Reactants Approach (0–5.5 s)" },
          description: {
            id: "Atas: 1 H₃O⁺ mendekati 1 OH⁻. Bawah: 1 Na⁺ (ungu CPK) & 1 NO₃⁻ mendekat sebagai ion spektator.",
            en: "Top: 1 H₃O⁺ approaches 1 OH⁻. Bottom: 1 Na⁺ (CPK violet) & 1 NO₃⁻ approach as spectator ions.",
          },
          cameraOrbit: "0deg 74deg 0.42m",
          cameraTarget: "0m 0.095m 0m",
          cameraLabel: { id: "Reaktan", en: "Reactants" },
        },
        {
          id: "ar4-single-s2",
          timeSeconds: 7.5,
          label: { id: "2. Transfer Proton H⁺ (5,5–11,2 dtk)", en: "2. H⁺ Proton Transfer (5.5–11.2 s)" },
          description: {
            id: "Proton H⁺ (oranye, lebih kecil dari H netral) berpindah dari H₃O⁺ menuju oksigen OH⁻.",
            en: "The orange H⁺ proton (smaller than neutral H) transfers from H₃O⁺ to OH⁻'s oxygen.",
          },
          cameraOrbit: "0deg 74deg 0.34m",
          cameraTarget: "0m 0.125m 0m",
          cameraLabel: { id: "Zoom Transfer H⁺", en: "Zoom H⁺ Transfer" },
        },
        {
          id: "ar4-single-s3",
          timeSeconds: 13.0,
          label: { id: "3. 2 H₂O & Spektator Bebas (11,2–21 dtk)", en: "3. 2 H₂O & Free Spectators (11.2–21 s)" },
          description: {
            id: "Terbentuk 2 molekul H₂O terpisah (104,5°). Di bawah, Na⁺ & NO₃⁻ berpisah kembali tanpa membentuk ikatan kovalen.",
            en: "Two separate H₂O molecules (104.5°) form. Below, Na⁺ & NO₃⁻ separate again without forming any bond.",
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

  // Live ion-pair counter & bulb intensity for AR 1 (web-only HUD & billboards)
  // UNIFIED FORMULA (identical to blender/generate_chemistry_ar.py):
  //   intensity = freeIonPairs / 10
  //   3D glow/halo scale = max(0.001, intensity)
  //   UI bulb percentage = Math.round(intensity * 100)
  const ar1Metrics = (() => {
    if (moduleData.id !== "ar1") return null;
    const t = currentTime;

    if (ar1AcidMode === "hno3") {
      const strongIonTimes = [88, 99, 110, 121, 132, 143, 154, 165, 176, 187].map((f) => f / SIM_FPS);
      const strongPairs = strongIonTimes.filter((st) => t >= st).length;
      return {
        mode: "hno3" as const,
        strongPairs,
        weakPairs: 0,
        strongBulbPct: Math.round((strongPairs / 10) * 100),
        weakBulbPct: 0,
        inEquilibrium: false,
      };
    }

    if (ar1AcidMode === "ch3cooh") {
      // Shared ionization cadence with HNO3: 88, 99 frames (5.5s, 6.1875s @ 16fps = 0.5x standard pace)
      const weakEvents: [number, number][] = [
        [88 / SIM_FPS, 1],
        [99 / SIM_FPS, 2],
        [192 / SIM_FPS, 3],
        [220 / SIM_FPS, 2],
        [258 / SIM_FPS, 3],
        [288 / SIM_FPS, 2],
        [318 / SIM_FPS, 1],
        [332 / SIM_FPS, 2],
      ];
      let weakPairs = 0;
      for (const [et, count] of weakEvents) {
        if (t >= et) weakPairs = count;
      }
      return {
        mode: "ch3cooh" as const,
        strongPairs: 0,
        weakPairs,
        strongBulbPct: 0,
        weakBulbPct: Math.round((weakPairs / 10) * 100),
        inEquilibrium: t >= 12.0,
      };
    }

    // Sequential Classic AR1 comparison (42s @ 16fps): HNO3 (0-21s), CH3COOH (21-42s)
    const strongIonTimes = [120, 131, 142, 153, 164, 175, 186, 197, 208, 219].map((f) => f / SIM_FPS);
    const weakEvents: [number, number][] = [
      [456 / SIM_FPS, 1],
      [467 / SIM_FPS, 2],
      [552 / SIM_FPS, 3],
      [576 / SIM_FPS, 2],
      [608 / SIM_FPS, 3],
      [630 / SIM_FPS, 2],
      [650 / SIM_FPS, 1],
      [658 / SIM_FPS, 2],
    ];
    const strongPairs = strongIonTimes.filter((st) => t >= st).length;
    let weakPairs = 0;
    for (const [et, count] of weakEvents) {
      if (t >= et) weakPairs = count;
    }
    return {
      mode: "both" as const,
      strongPairs,
      weakPairs,
      strongBulbPct: Math.round((strongPairs / 10) * 100),
      weakBulbPct: Math.round((weakPairs / 10) * 100),
      inEquilibrium: t >= 33,
    };
  })();

  // Live kinetics counter for AR 3 (4 rapid waves in HNO3 vs 1 slow wave in CH3COOH @ 16fps)
  const ar3Metrics = (() => {
    if (moduleData.id !== "ar3") return null;
    const t = currentTime;
    const strongProtTimes = [152, 194, 240, 288].map((f) => f / SIM_FPS);
    const strongCo2Times = [168, 210, 256, 304].map((f) => f / SIM_FPS);
    const weakProtTime = 248 / SIM_FPS;
    const weakCo2Time = 276 / SIM_FPS;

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
        className={`relative w-full min-w-0 max-w-full select-none overflow-hidden rounded-2xl border border-[#d5e2df] bg-gradient-to-b from-[#eaf4f2] to-[#f8fbfa] shadow-sm ${
          isFullscreen ? "fixed inset-0 z-50 h-dvh w-screen rounded-none" : "h-[370px] sm:h-[440px] lg:h-[460px]"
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
        <div className="pointer-events-none absolute inset-x-3 top-3 z-10 flex items-center justify-between gap-2">
          <div className="pointer-events-auto inline-flex shrink-0 items-center gap-1.5 rounded-full border border-[#d5e2df] bg-white/90 px-2.5 py-1 text-xs font-bold text-[#102a24] shadow-sm backdrop-blur">
            <span className="inline-block h-2 w-2 rounded-full bg-[#0d6e5c]" aria-hidden="true" />
            <span>{moduleData.code}</span>
          </div>

          <div className="pointer-events-auto flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              onClick={handleZoomIn}
              title={lang === "id" ? "Perbesar" : "Zoom In"}
              className="compact-pill inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white"
              aria-label={lang === "id" ? "Perbesar model" : "Zoom in model"}
            >
              <ZoomIn className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={handleResetCamera}
              title={lang === "id" ? "Reset Kamera" : "Reset Camera"}
              className="compact-pill inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white"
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
              className="compact-pill inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#d5e2df] bg-white/90 text-[#102a24] shadow-sm backdrop-blur hover:bg-white"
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
                      ar1AcidMode !== "both" && currentTime < 5.5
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
                    ? lang === "id" ? "10 molekul HNO₃" : "10 HNO₃ molecules"
                    : lang === "id" ? "10 molekul CH₃COOH" : "10 CH₃COOH molecules"}
                </div>
                <div
                  key="hotspot-s1-anion"
                  slot="hotspot-s1-anion"
                  data-position="-0.055 0.090 0.04"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar1AcidMode !== "both" && currentTime >= 5.5
                        ? "inline-block"
                        : "none",
                  }}
                  className={`pointer-events-none rounded-full border bg-white/95 px-2 py-0.5 text-[10px] font-bold shadow-sm ${
                    ar1AcidMode === "hno3"
                      ? "border-blue-200 text-blue-800"
                      : "border-slate-300 text-slate-800"
                  }`}
                >
                  {ar1AcidMode === "hno3" ? "NO₃⁻" : "CH₃COO⁻"}
                </div>
                <div
                  key="hotspot-s1-cation"
                  slot="hotspot-s1-cation"
                  data-position="0.055 0.100 0.04"
                  data-normal="0 0 1"
                  style={{
                    display:
                      ar1AcidMode !== "both" && currentTime >= 5.5
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-orange-300 bg-orange-50/95 px-2 py-0.5 text-[10px] font-bold text-orange-700 shadow-sm"
                >
                  H⁺ (H₃O⁺)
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
                  style={{ display: ar1AcidMode === "both" && currentTime < 7.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-rose-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-rose-800 shadow-sm"
                >
                  {lang === "id" ? "10 molekul HNO₃" : "10 HNO₃ molecules"}
                </div>
                <div
                  key="hotspot-mol-right"
                  slot="hotspot-mol-right"
                  data-position="0.155 0.115 0.098"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime < 28.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-emerald-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-emerald-800 shadow-sm"
                >
                  {lang === "id" ? "10 molekul CH₃COOH" : "10 CH₃COOH molecules"}
                </div>
                <div
                  key="hotspot-charge-no3"
                  slot="hotspot-charge-no3"
                  data-position="-0.205 0.090 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 7.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-blue-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-blue-800 shadow-sm"
                >
                  NO₃⁻
                </div>
                <div
                  key="hotspot-charge-hl"
                  slot="hotspot-charge-hl"
                  data-position="-0.105 0.100 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 7.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-orange-300 bg-orange-50/95 px-2 py-0.5 text-[10px] font-bold text-orange-700 shadow-sm"
                >
                  H⁺ (H₃O⁺)
                </div>
                <div
                  key="hotspot-charge-ac"
                  slot="hotspot-charge-ac"
                  data-position="0.105 0.090 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 28.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-slate-300 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-slate-800 shadow-sm"
                >
                  CH₃COO⁻
                </div>
                <div
                  key="hotspot-charge-hr"
                  slot="hotspot-charge-hr"
                  data-position="0.205 0.100 0.04"
                  data-normal="0 0 1"
                  style={{ display: ar1AcidMode === "both" && currentTime >= 28.5 ? "inline-block" : "none" }}
                  className="pointer-events-none rounded-full border border-orange-300 bg-orange-50/95 px-2 py-0.5 text-[10px] font-bold text-orange-700 shadow-sm"
                >
                  H⁺ (H₃O⁺)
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
                    ? currentTime < 6.0 || currentTime >= 21.75
                      ? lang === "id" ? "CH₃COOH (Asam / Donor H⁺)" : "CH₃COOH (Acid / H⁺ Donor)"
                      : currentTime < 17.0
                        ? lang === "id" ? "CH₃COO⁻ (Basa Konjugat)" : "CH₃COO⁻ (Conjugate Base)"
                        : lang === "id" ? "CH₃COO⁻ ← menerima H⁺ balik (⇌)" : "CH₃COO⁻ ← regains H⁺ (⇌)"
                    : currentTime < 13.25
                      ? lang === "id" ? "HNO₃ (Asam / Donor H⁺)" : "HNO₃ (Acid / H⁺ Donor)"
                      : lang === "id" ? "NO₃⁻ (Basa Konjugat)" : "NO₃⁻ (Conjugate Base)"}
                </div>
                <div
                  key="ar2-right"
                  slot="hotspot-ws-ar2-right"
                  data-position="0.105 0.155 0"
                  data-normal="0 0 1"
                  className="pointer-events-none rounded-full border border-sky-200 bg-white/95 px-2 py-0.5 text-[10px] font-bold text-sky-800 shadow-sm"
                >
                  {ar2AcidMode === "ch3cooh"
                    ? currentTime < 11.0 || currentTime >= 17.0
                      ? lang === "id" ? "H₂O (Basa / Akseptor H⁺)" : "H₂O (Base / H⁺ Acceptor)"
                      : lang === "id" ? "H₃O⁺ (Asam Konjugat ⇌)" : "H₃O⁺ (Conjugate Acid ⇌)"
                    : currentTime < 13.25
                      ? lang === "id" ? "H₂O (Basa / Akseptor H⁺)" : "H₂O (Base / H⁺ Acceptor)"
                      : lang === "id" ? "H₃O⁺ (Asam Konjugat)" : "H₃O⁺ (Conjugate Acid)"}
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
                        ((currentTime >= 152 / SIM_FPS && currentTime < 168 / SIM_FPS) ||
                          (currentTime >= 194 / SIM_FPS && currentTime < 210 / SIM_FPS) ||
                          (currentTime >= 240 / SIM_FPS && currentTime < 256 / SIM_FPS) ||
                          (currentTime >= 288 / SIM_FPS && currentTime < 304 / SIM_FPS))) ||
                        (ar3AcidMode === "ch3cooh" && currentTime >= 248 / SIM_FPS && currentTime < 276 / SIM_FPS))
                        ? "inline-block"
                        : "none",
                  }}
                  className="pointer-events-none rounded-full border border-amber-400 bg-amber-50/95 px-2 py-0.5 text-[10px] font-bold text-amber-900 shadow-sm"
                >
                  {lang === "id" ? "H₂CO₃ (intermediat → H₂O + CO₂↑)" : "H₂CO₃ (intermediate → H₂O + CO₂↑)"}
                </div>
                {/* Side-by-side comparison labels (both mode) so fast vs slow contrast is unmistakable! */}
                <div
                  key="ar3-both-left"
                  slot="hotspot-ar3-both-left"
                  data-position={currentTime < 8.0 ? "-0.065 0.176 0.03" : "-0.130 0.168 0.03"}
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
                  data-position={currentTime < 8.0 ? "0.065 0.176 0.03" : "0.130 0.168 0.03"}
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
                  data-position="-0.012 0.175 0.025"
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
                  data-position="0.062 0.105 0.04"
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
                    ? lang === "id" ? "Ca²⁺ & NO₃⁻ bebas" : "Free Ca²⁺ & NO₃⁻"
                    : lang === "id" ? "Ca²⁺ & CH₃COO⁻ bebas" : "Free Ca²⁺ & CH₃COO⁻"}
                </div>
              </>
            )}
          </model-viewer>
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-[#4a6660]">
            {lang === "id" ? "Memuat penampil 3D WebAR..." : "Loading 3D WebAR viewer..."}
          </div>
        )}

        {/* Primary Launch AR CTA at bottom-right */}
        <div className="pointer-events-none absolute inset-x-3 bottom-3 z-10 flex items-center justify-end gap-2 sm:justify-between">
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
              ? "Atas: 1 H₃O⁺ mendonorkan proton (H⁺) ke 1 OH⁻ membentuk 2 molekul H₂O terpisah (104,5°). Bawah: 1 Na⁺ (ungu CPK) & 1 NO₃⁻ (resonansi simetris) saling mendekat tanpa berikatan kovalen."
              : "Top: 1 H₃O⁺ transfers a proton (H⁺) to 1 OH⁻ forming 2 separate H₂O molecules (104.5°). Bottom: 1 Na⁺ (CPK violet) & symmetric NO₃⁻ approach without forming any bond."}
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
                {ar1AcidMode === "ch3cooh"
                  ? lang === "id" ? "Bohlam: 100%" : "Bulb: 100%"
                  : lang === "id" ? `Bohlam: ${ar1Metrics.strongBulbPct}%` : `Bulb: ${ar1Metrics.strongBulbPct}%`}
              </span>
            </div>
            {ar1AcidMode === "ch3cooh" ? (
              <p className="mt-1.5 text-xs text-[#4a6660]">
                {lang === "id"
                  ? "Terionisasi sempurna (10/10 pasang ion bebas) → lampu menyala 100% terang."
                  : "Ionizes completely (10/10 free ion pairs) → bulb glows brightly at 100%."}
              </p>
            ) : (
              <>
                <div className="mt-1.5 flex items-baseline justify-between">
                  <span className="text-xs text-[#4a6660]">
                    {lang === "id" ? "Pasangan ion bebas:" : "Free ion pairs:"}
                  </span>
                  <span className="font-mono text-base font-bold text-[#102a24]">
                    {ar1Metrics.strongPairs} / 10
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
                {ar1AcidMode === "hno3"
                  ? lang === "id" ? "Bohlam: ~20%" : "Bulb: ~20%"
                  : lang === "id" ? `Bohlam: ${ar1Metrics.weakBulbPct}%` : `Bulb: ${ar1Metrics.weakBulbPct}%`}
              </span>
            </div>
            {ar1AcidMode === "hno3" ? (
              <p className="mt-1.5 text-xs text-[#4a6660]">
                {lang === "id"
                  ? "Terionisasi sebagian (~2/10 dalam kesetimbangan ⇌, 8 tetap utuh) → lampu redup (~20%)."
                  : "Ionizes partially (~2/10 in ⇌ equilibrium, 8 remain intact) → bulb glows dimly (~20%)."}
              </p>
            ) : (
              <>
                <div className="mt-1.5 flex items-baseline justify-between gap-2">
                  <span className="text-xs text-[#4a6660]">
                    {lang === "id" ? "Pasangan ion bebas:" : "Free ion pairs:"}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {ar1Metrics.inEquilibrium && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                        {lang === "id" ? "⇌ Kesetimbangan" : "⇌ Equilibrium"}
                      </span>
                    )}
                    <span className="font-mono text-base font-bold text-[#102a24]">
                      {ar1Metrics.weakPairs} / 10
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
                  ? lang === "id" ? "0–8 dtk · Makro" : "0–8 s · Macro"
                  : lang === "id" ? "8–24 dtk · Molekuler" : "8–24 s · Molecular"}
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
                    {ar3Metrics.strongEroded}/4 · CO₂↑: {ar3Metrics.strongCo2} · H⁺: {ar3Metrics.strongHFree}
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
                  applyCameraPreset("full", "0deg 74deg 0.44m", "0m 0.095m 0m");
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
                  ? lang === "id" ? "0–8 dtk · Makro" : "0–8 s · Macro"
                  : lang === "id" ? "8–24 dtk · Molekuler" : "8–24 s · Molecular"}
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
                    {ar3Metrics.weakEroded}/4 · CO₂↑: {ar3Metrics.weakCo2} · H⁺: {ar3Metrics.weakHFree}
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
                  applyCameraPreset("full", "0deg 74deg 0.44m", "0m 0.095m 0m");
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
                  ? `Buret: Na⁺=${ar4Metrics.buretteRemaining}, OH⁻=${ar4Metrics.buretteRemaining}`
                  : `Burette: Na⁺=${ar4Metrics.buretteRemaining}, OH⁻=${ar4Metrics.buretteRemaining}`}
              </span>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${ar4Metrics.badgeClass}`}>
                {ar4Metrics.colorLabel[lang]}
              </span>
            </div>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs sm:grid-cols-6">
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-orange-700">H₃O⁺</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.h3o}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-red-700">OH⁻</div>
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
              <div className="font-bold text-sky-700">NO₃⁻</div>
              <div className="font-mono font-bold text-[#102a24]">{ar4Metrics.no3}</div>
            </div>
            <div className="rounded-lg bg-[#f8fbfa] px-2 py-1.5">
              <div className="font-bold text-amber-700">BTB</div>
              <div className="font-mono text-[11px] font-bold text-[#102a24]">{ar4Metrics.ind}</div>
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

      {/* Animation Scrubber & Playback Bar */}
      <div className="rounded-2xl border border-[#d5e2df] bg-white p-3.5 shadow-sm">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={togglePlay}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#0d6e5c] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#095446]"
          >
            {isPlaying ? (
              <Pause className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            <span>{isPlaying ? (lang === "id" ? "Jeda" : "Pause") : lang === "id" ? "Putar" : "Play"}</span>
          </button>

          <button
            type="button"
            onClick={replayAnimation}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#d5e2df] bg-[#f4f7f6] px-3 py-1.5 text-xs font-medium text-[#102a24] hover:bg-[#e6f4f1]"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{lang === "id" ? "Ulangi" : "Replay"}</span>
          </button>

          <div className="flex min-w-[160px] flex-1 items-center gap-2.5">
            <label htmlFor="anim-scrubber" className="sr-only">
              {lang === "id" ? "Garis waktu animasi" : "Animation timeline"}
            </label>
            <input
              id="anim-scrubber"
              type="range"
              min={0}
              max={duration}
              step={0.1}
              value={Math.min(currentTime, duration)}
              onChange={(e) => seekTo(Number(e.target.value))}
              className="h-2 w-full cursor-pointer accent-[#0d6e5c]"
            />
            <span className="w-20 shrink-0 text-right font-mono text-xs text-[#4a6660]">
              {formatTime(currentTime)} / {formatTime(duration)}
            </span>
          </div>
        </div>

        {/* Clickable Process Stages ("Tahapan Proses") */}
        <div
          className={`mt-3 grid gap-2 ${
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
                  <span className="font-mono text-[11px] text-[#4a6660]">
                    {formatTime(stage.timeSeconds)}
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

      {/* Molecule / Species Legend */}
      <div className="rounded-2xl border border-[#d5e2df] bg-white p-3.5 shadow-sm">
        <h3 className="text-xs font-bold tracking-wide text-[#4a6660] uppercase">
          {lang === "id" ? "Keterangan Warna Molekul & Ion (Standar Molymod)" : "Molecule & Ion Color Legend (Molymod Standard)"}
        </h3>
        <ul className="mt-2.5 flex flex-wrap gap-2.5">
          {moduleData.atomLegend.map((item) => (
            <li
              key={item.symbol}
              className="inline-flex items-center gap-2 rounded-full border border-[#d5e2df] bg-[#f8fbfa] px-3 py-1 text-xs"
            >
              <span
                className="inline-block h-3.5 w-3.5 rounded-full border border-black/15"
                style={{ backgroundColor: item.color }}
                aria-hidden="true"
              />
              <span className="font-bold text-[#102a24]">{item.symbol}</span>
              <span className="text-[#4a6660]">{item.label[lang]}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Copy, ExternalLink, X } from "lucide-react";
import type { ChemistryModule, Lang } from "@/data/modules";

interface MoodleEmbedDialogProps {
  open: boolean;
  onClose: () => void;
  activeModule: ChemistryModule;
  lang: Lang;
}

export function MoodleEmbedDialog({
  open,
  onClose,
  activeModule,
  lang,
}: MoodleEmbedDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [origin, setOrigin] = useState(
    process.env.NEXT_PUBLIC_APP_URL || "https://arkakevi2.vrealityid.com"
  );

  useEffect(() => {
    if (typeof window !== "undefined") {
      setOrigin(window.location.origin);
    }
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  // Light-dismiss fallback for browsers without <dialog closedby="any"> (e.g. Safari)
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;

    const handleBackdropClick = (event: MouseEvent) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      const inside =
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width;
      if (!inside) dialog.close();
    };

    dialog.addEventListener("click", handleBackdropClick);
    return () => dialog.removeEventListener("click", handleBackdropClick);
  }, []);

  const directUrl = `${origin}/?scene=${activeModule.id}&lang=${lang}`;
  const embedUrl = `${origin}/?scene=${activeModule.id}&lang=${lang}&embed=1`;
  const iframeSnippet = `<iframe
  src="${embedUrl}"
  title="${activeModule.code}: ${activeModule.title[lang]}"
  width="100%"
  height="680"
  style="border:1px solid #d5e2df; border-radius:12px;"
  allow="camera; xr-spatial-tracking; fullscreen"
  allowfullscreen
></iframe>`;

  const copyText = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch {
      // Fallback ignored if clipboard is blocked
    }
  };

  return (
    <dialog
      ref={dialogRef}
      onClose={onClose}
      {...({ closedby: "any" } as Record<string, string>)}
      aria-labelledby="moodle-dialog-title"
      className="m-auto hidden w-[min(92vw,680px)] rounded-2xl border border-[#d5e2df] bg-white p-0 text-[#102a24] shadow-2xl backdrop:bg-black/50 backdrop:backdrop-blur-[2px] open:block"
    >
      <div className="flex max-h-[90dvh] flex-col overflow-hidden">
        <div className="flex shrink-0 items-center justify-between gap-3 border-b border-[#d5e2df] px-4 py-3.5 sm:px-5 sm:py-4">
          <h2 id="moodle-dialog-title" className="text-base font-bold sm:text-lg">
            {lang === "id" ? "Integrasi ke Moodle LMS" : "Moodle LMS Integration"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label={lang === "id" ? "Tutup dialog" : "Close dialog"}
            className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-[#d5e2df] text-[#4a6660] hover:bg-[#f4f7f6] md:h-10 md:w-10"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <div className="space-y-4 overflow-y-auto p-4 text-sm leading-relaxed sm:p-5">
          <p className="text-[#4a6660]">
            {lang === "id"
              ? "Proyek WebAR ini sudah dikonfigurasi agar dapat ditautkan atau di-embed ke Moodle (Page, Lesson, atau aktivitas URL) untuk modul "
              : "This WebAR app is configured to link or embed directly inside Moodle (Page, Lesson, or URL activity) for "}
            <strong className="text-[#102a24]">{activeModule.code}</strong>.
          </p>

          <div className="rounded-xl border border-[#d5e2df] bg-[#f4f7f6] p-3.5 sm:p-4">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-semibold text-[#102a24]">
                {lang === "id"
                  ? "Opsi 1 (Paling Andal untuk AR HP): Aktivitas URL Moodle"
                  : "Option 1 (Most Reliable for Mobile AR): Moodle URL Activity"}
              </h3>
              <button
                type="button"
                onClick={() => copyText("url", directUrl)}
                className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-lg bg-[#0d6e5c] px-3 py-1.5 text-xs font-medium whitespace-nowrap text-white hover:bg-[#095446] md:min-h-[36px]"
              >
                {copiedKey === "url" ? (
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {copiedKey === "url"
                  ? lang === "id"
                    ? "Tersalin"
                    : "Copied"
                  : lang === "id"
                    ? "Salin URL"
                    : "Copy URL"}
              </button>
            </div>
            <code className="block break-all rounded-lg bg-white px-3 py-2 text-xs text-[#102a24]">
              {directUrl}
            </code>
            <p className="mt-2 text-xs text-[#4a6660]">
              {lang === "id"
                ? "Membuka WebAR di browser penuh (Chrome Android / Safari iOS) sehingga WebXR, Scene Viewer, dan AR Quick Look berjalan tanpa batasan sandbox iframe."
                : "Opens WebAR in the native mobile browser (Android Chrome / iOS Safari) so WebXR, Scene Viewer, and AR Quick Look run without iframe sandbox limits."}
            </p>
          </div>

          <div className="rounded-xl border border-[#d5e2df] bg-[#f4f7f6] p-3.5 sm:p-4">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-semibold text-[#102a24]">
                {lang === "id"
                  ? "Opsi 2: Embed Iframe di Moodle Page / Label"
                  : "Option 2: Iframe Embed in Moodle Page / Label"}
              </h3>
              <button
                type="button"
                onClick={() => copyText("iframe", iframeSnippet)}
                className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-lg border border-[#0d6e5c] bg-white px-3 py-1.5 text-xs font-medium whitespace-nowrap text-[#0d6e5c] hover:bg-[#e6f4f1] md:min-h-[36px]"
              >
                {copiedKey === "iframe" ? (
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {copiedKey === "iframe"
                  ? lang === "id"
                    ? "Tersalin"
                    : "Copied"
                  : lang === "id"
                    ? "Salin HTML"
                    : "Copy HTML"}
              </button>
            </div>
            <pre className="overflow-x-auto rounded-lg bg-white p-3 text-xs text-[#102a24]">
              <code>{iframeSnippet}</code>
            </pre>
            <p className="mt-2 flex items-center gap-1.5 text-xs text-[#4a6660]">
              <ExternalLink className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {lang === "id"
                ? "Mode ?embed=1 menyembunyikan header luar dan menyediakan tombol Buka AR Tab Baru jika perangkat membatasi kamera di dalam iframe."
                : "Mode ?embed=1 hides the outer header and keeps an Open Full AR Tab button if a mobile browser restricts camera/AR inside iframes."}
            </p>
          </div>
        </div>
      </div>
    </dialog>
  );
}

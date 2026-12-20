"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  Atom,
  BookOpenCheck,
  CheckCircle2,
  ExternalLink,
  FlaskConical,
  GraduationCap,
  Share2,
  XCircle,
} from "lucide-react";
import { CHEMISTRY_MODULES, type ChemistryModule, type Lang } from "@/data/modules";
import { WebARViewer } from "@/components/WebARViewer";
import { MoodleEmbedDialog } from "@/components/MoodleEmbedDialog";

type PanelTab = "concepts" | "symbolic" | "check";

export function ChemistryARApp() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const paramScene = searchParams.get("scene");
  const paramLang = searchParams.get("lang");
  const isEmbed = searchParams.get("embed") === "1";

  const [lang, setLang] = useState<Lang>(paramLang === "en" ? "en" : "id");
  const [activeId, setActiveId] = useState<ChemistryModule["id"]>(
    CHEMISTRY_MODULES.some((m) => m.id === paramScene)
      ? (paramScene as ChemistryModule["id"])
      : "ar1"
  );
  const [activeTab, setActiveTab] = useState<PanelTab>("concepts");
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>({});
  const [moodleOpen, setMoodleOpen] = useState(false);
  const [ar2SelectedAcid, setAr2SelectedAcid] = useState<"hno3" | "ch3cooh">("hno3");

  const tabRefs = useRef<Record<PanelTab, HTMLButtonElement | null>>({
    concepts: null,
    symbolic: null,
    check: null,
  });

  const activeModule =
    CHEMISTRY_MODULES.find((m) => m.id === activeId) ?? CHEMISTRY_MODULES[0];

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    if (paramLang === "id" || paramLang === "en") {
      setLang(paramLang);
    }
  }, [paramLang]);

  useEffect(() => {
    if (paramScene && CHEMISTRY_MODULES.some((m) => m.id === paramScene)) {
      setActiveId(paramScene as ChemistryModule["id"]);
    }
  }, [paramScene]);

  const updateQuery = (nextScene: ChemistryModule["id"], nextLang: Lang) => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("scene", nextScene);
    params.set("lang", nextLang);
    if (typeof window !== "undefined") {
      window.history.replaceState(null, "", `/?${params.toString()}`);
    } else {
      router.replace(`/?${params.toString()}`, { scroll: false });
    }
  };

  const handleSelectModule = (id: ChemistryModule["id"]) => {
    setActiveId(id);
    updateQuery(id, lang);
  };

  const handleToggleLang = (nextLang: Lang) => {
    setLang(nextLang);
    updateQuery(activeId, nextLang);
  };

  const tabOrder: PanelTab[] = ["concepts", "symbolic", "check"];

  const handleTabKeyDown = (e: React.KeyboardEvent, current: PanelTab) => {
    const idx = tabOrder.indexOf(current);
    let nextIdx = idx;
    if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabOrder.length;
    else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabOrder.length) % tabOrder.length;
    else if (e.key === "Home") nextIdx = 0;
    else if (e.key === "End") nextIdx = tabOrder.length - 1;
    else return;

    e.preventDefault();
    const nextTab = tabOrder[nextIdx];
    setActiveTab(nextTab);
    tabRefs.current[nextTab]?.focus();
  };

  const selectedOption = selectedAnswers[activeModule.id];
  const isCorrect = selectedOption === activeModule.quickCheck.correctId;

  return (
    <div className="flex min-h-dvh w-full max-w-full flex-col bg-[#f4f7f6] text-[#102a24]">
      {/* Header (hidden in Moodle ?embed=1 mode; replaced with compact bar) */}
      {!isEmbed ? (
        <header className="border-b border-[#d5e2df] bg-white">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#0d6e5c] text-white shadow-sm">
                <FlaskConical className="h-5 w-5" aria-hidden="true" />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-bold tracking-tight text-[#102a24]">
                  ChemAR v2 · Verified Chemistry Lab
                </p>
                <p className="text-xs text-[#4a6660]">
                  {lang === "id"
                    ? "Media Pembelajaran WebAR Kimia · Edisi Audit RDKit & PubChem"
                    : "Chemistry WebAR Learning Media · RDKit & PubChem Audited Edition"}
                </p>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              <button
                type="button"
                onClick={() => setMoodleOpen(true)}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#d5e2df] bg-[#f4f7f6] px-3 py-1.5 text-xs font-semibold whitespace-nowrap text-[#102a24] hover:bg-[#e6f4f1]"
              >
                <Share2 className="h-3.5 w-3.5 shrink-0 text-[#0d6e5c]" aria-hidden="true" />
                <span className="sm:hidden">Moodle</span>
                <span className="hidden sm:inline">
                  {lang === "id" ? "Integrasi Moodle" : "Moodle Embed"}
                </span>
              </button>

              <div
                role="group"
                aria-label={lang === "id" ? "Pilih Bahasa" : "Language Switcher"}
                className="inline-flex min-h-[44px] items-center rounded-xl border border-[#d5e2df] bg-[#f4f7f6] p-1 md:min-h-[40px]"
              >
                <button
                  type="button"
                  onClick={() => handleToggleLang("id")}
                  aria-pressed={lang === "id"}
                  className={`min-h-[40px] min-w-[44px] rounded-lg px-3 py-1.5 text-xs font-bold transition md:min-h-[34px] md:min-w-[38px] ${
                    lang === "id"
                      ? "bg-[#0d6e5c] text-white shadow-sm"
                      : "text-[#4a6660] hover:text-[#102a24]"
                  }`}
                >
                  ID
                </button>
                <button
                  type="button"
                  onClick={() => handleToggleLang("en")}
                  aria-pressed={lang === "en"}
                  className={`min-h-[40px] min-w-[44px] rounded-lg px-3 py-1.5 text-xs font-bold transition md:min-h-[34px] md:min-w-[38px] ${
                    lang === "en"
                      ? "bg-[#0d6e5c] text-white shadow-sm"
                      : "text-[#4a6660] hover:text-[#102a24]"
                  }`}
                >
                  EN
                </button>
              </div>
            </div>
          </div>
        </header>
      ) : (
        <header className="border-b border-[#d5e2df] bg-white px-4 py-2">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold text-[#0d6e5c]">
              ChemAR · {activeModule.code}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => handleToggleLang(lang === "id" ? "en" : "id")}
                className="min-h-[40px] rounded-lg border border-[#d5e2df] bg-[#f4f7f6] px-3 py-1.5 text-xs font-bold text-[#102a24] md:min-h-[34px]"
              >
                {lang === "id" ? "ID / EN" : "EN / ID"}
              </button>
              <a
                href={`/?scene=${activeModule.id}&lang=${lang}`}
                target="_blank"
                rel="noopener noreferrer"
                className="touch-target inline-flex items-center gap-1 rounded-lg bg-[#0d6e5c] px-3 py-1.5 text-xs font-semibold whitespace-nowrap text-white hover:bg-[#095446]"
              >
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{lang === "id" ? "Buka AR Tab Penuh" : "Open Full AR Tab"}</span>
              </a>
            </div>
          </div>
        </header>
      )}

      {/* Module Navigation Strip */}
      <nav
        aria-label={lang === "id" ? "Pilih Modul AR Kimia" : "Select Chemistry AR Module"}
        className="border-b border-[#d5e2df] bg-white/80 backdrop-blur"
      >
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-2 px-4 py-2.5 sm:px-6 md:grid-cols-4">
          {CHEMISTRY_MODULES.map((mod) => {
            const selected = mod.id === activeModule.id;
            return (
              <button
                key={mod.id}
                type="button"
                onClick={() => handleSelectModule(mod.id)}
                aria-current={selected ? "page" : undefined}
                className={`flex min-h-[44px] items-center gap-2 rounded-xl border px-2.5 py-2 text-left text-xs transition sm:px-3 ${
                  selected
                    ? "border-[#0d6e5c] bg-[#0d6e5c] text-white shadow-sm"
                    : "border-[#d5e2df] bg-white text-[#102a24] hover:bg-[#e6f4f1]"
                }`}
              >
                <span
                  className={`shrink-0 rounded-md px-1.5 py-0.5 font-mono text-[11px] font-bold ${
                    selected ? "bg-white/20 text-white" : "bg-[#e6f4f1] text-[#0d6e5c]"
                  }`}
                >
                  {mod.code}
                </span>
                <span className="leading-snug font-semibold">
                  {mod.shortTitle[lang]}
                </span>
              </button>
            );
          })}
        </div>
      </nav>

      {/* Main Learning Workspace */}
      <main className="mx-auto w-full min-w-0 max-w-7xl flex-1 overflow-x-hidden px-4 py-5 sm:px-6">
        <div className="mb-4">
          <h1 className="text-xl font-bold tracking-tight text-[#102a24] sm:text-2xl">
            {activeModule.id === "ar2" && ar2SelectedAcid === "ch3cooh"
              ? lang === "id"
                ? "Transfer Proton Brønsted–Lowry (CH₃COOH + H₂O ⇌)"
                : "Brønsted–Lowry Proton Transfer (CH₃COOH + H₂O ⇌)"
              : activeModule.title[lang]}
          </h1>
          <p className="mt-1 text-sm text-[#4a6660]">{activeModule.subtitle[lang]}</p>
        </div>

        <div className="grid min-w-0 gap-6 lg:grid-cols-12">
          {/* Left 7 cols: WebAR 3D Viewport + Timeline + Atom Legend */}
          <section className="min-w-0 lg:col-span-7">
            <WebARViewer
              moduleData={activeModule}
              lang={lang}
              onAr2AcidChange={setAr2SelectedAcid}
            />
          </section>

          {/* Right 5 cols: Johnstone's Triangle & Quick Check Tabs */}
          <aside className="min-w-0 lg:col-span-5">
            <div className="@container min-w-0 rounded-2xl border border-[#d5e2df] bg-white shadow-sm">
              <div
                role="tablist"
                aria-label={
                  lang === "id"
                    ? "Analisis Konsep Kimia"
                    : "Chemistry Concept Analysis"
                }
                className="grid grid-cols-3 border-b border-[#d5e2df]"
              >
                <button
                  ref={(el) => {
                    tabRefs.current.concepts = el;
                  }}
                  type="button"
                  role="tab"
                  id="tab-concepts"
                  aria-selected={activeTab === "concepts"}
                  tabIndex={activeTab === "concepts" ? 0 : -1}
                  onClick={() => setActiveTab("concepts")}
                  onKeyDown={(e) => handleTabKeyDown(e, "concepts")}
                  className="flex flex-col items-center justify-center gap-1 px-1.5 py-2.5 text-center text-[11px] leading-tight font-bold @[420px]:flex-row @[420px]:gap-1.5 @[420px]:px-3 @[420px]:text-xs"
                >
                  <Atom className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{lang === "id" ? "Makro & Submikro" : "Macro & Submicro"}</span>
                </button>

                <button
                  ref={(el) => {
                    tabRefs.current.symbolic = el;
                  }}
                  type="button"
                  role="tab"
                  id="tab-symbolic"
                  aria-selected={activeTab === "symbolic"}
                  tabIndex={activeTab === "symbolic" ? 0 : -1}
                  onClick={() => setActiveTab("symbolic")}
                  onKeyDown={(e) => handleTabKeyDown(e, "symbolic")}
                  className="flex flex-col items-center justify-center gap-1 px-1.5 py-2.5 text-center text-[11px] leading-tight font-bold @[420px]:flex-row @[420px]:gap-1.5 @[420px]:px-3 @[420px]:text-xs"
                >
                  <GraduationCap className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{lang === "id" ? "Level Simbolik" : "Symbolic Level"}</span>
                </button>

                <button
                  ref={(el) => {
                    tabRefs.current.check = el;
                  }}
                  type="button"
                  role="tab"
                  id="tab-check"
                  aria-selected={activeTab === "check"}
                  tabIndex={activeTab === "check" ? 0 : -1}
                  onClick={() => setActiveTab("check")}
                  onKeyDown={(e) => handleTabKeyDown(e, "check")}
                  className="flex flex-col items-center justify-center gap-1 px-1.5 py-2.5 text-center text-[11px] leading-tight font-bold @[420px]:flex-row @[420px]:gap-1.5 @[420px]:px-3 @[420px]:text-xs"
                >
                  <BookOpenCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{lang === "id" ? "Cek Konsep" : "Quick Check"}</span>
                </button>
              </div>

              {/* Panel 1: Macro & Submicro */}
              <div
                role="tabpanel"
                aria-labelledby="tab-concepts"
                hidden={activeTab !== "concepts"}
                tabIndex={activeTab === "concepts" ? 0 : undefined}
              >
                <div className="space-y-4 p-4">
                  <div className="rounded-xl border border-[#d5e2df] bg-[#f8fbfa] p-3.5">
                    <h2 className="text-xs font-bold tracking-wide text-[#0d6e5c] uppercase">
                      {lang === "id"
                        ? "Level Makroskopik (Pengamatan Nyata)"
                        : "Macroscopic Level (Observable)"}
                    </h2>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#102a24]">
                      {activeModule.macro[lang]}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#d5e2df] bg-[#e6f4f1]/60 p-3.5">
                    <h2 className="text-xs font-bold tracking-wide text-[#0d6e5c] uppercase">
                      {lang === "id"
                        ? "Level Submikroskopik (Molekul & Ion)"
                        : "Submicroscopic Level (Molecules & Ions)"}
                    </h2>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#102a24]">
                      {activeModule.submicro[lang]}
                    </p>
                  </div>

                  {activeModule.notes && activeModule.notes.length > 0 && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5">
                      <h3 className="text-xs font-bold tracking-wide text-amber-900 uppercase">
                        {lang === "id" ? "Catatan Ilmiah Penting" : "Key Scientific Notes"}
                      </h3>
                      <ul className="mt-1.5 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-amber-950">
                        {activeModule.notes.map((note, idx) => (
                          <li key={idx}>{note[lang]}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>

              {/* Panel 2: Symbolic Equations */}
              <div
                role="tabpanel"
                aria-labelledby="tab-symbolic"
                hidden={activeTab !== "symbolic"}
                tabIndex={activeTab === "symbolic" ? 0 : undefined}
              >
                <div className="space-y-3 p-4">
                  <h2 className="text-xs font-bold tracking-wide text-[#0d6e5c] uppercase">
                    {lang === "id"
                      ? "Persamaan Reaksi & Representasi Simbolik"
                      : "Chemical Equations & Symbolic Representation"}
                  </h2>
                  <ul className="space-y-2.5">
                    {activeModule.symbolicEquations.map((eq, idx) => {
                      const text = typeof eq === "string" ? eq : eq[lang];
                      return (
                        <li
                          key={idx}
                          className="overflow-x-auto break-words rounded-xl border border-[#d5e2df] bg-[#f8fbfa] px-3.5 py-2.5 font-mono text-xs leading-relaxed text-[#102a24] sm:text-sm"
                        >
                          {text}
                        </li>
                      );
                    })}
                  </ul>
                  <p className="text-xs leading-relaxed text-[#4a6660]">
                    {lang === "id"
                      ? "Panah tunggal (→) menunjukkan asam terionisasi sempurna; panah ganda (⇌) menunjukkan reaksi ionisasi bolak-balik pada asam lemah."
                      : "A single arrow (→) indicates complete ionization for strong acids; double arrows (⇌) indicate reversible ionization equilibrium for weak acids."}
                  </p>
                </div>
              </div>

              {/* Panel 3: Quick Concept Check */}
              <div
                role="tabpanel"
                aria-labelledby="tab-check"
                hidden={activeTab !== "check"}
                tabIndex={activeTab === "check" ? 0 : undefined}
              >
                <div className="space-y-3.5 p-4">
                  <h2 className="text-xs font-bold tracking-wide text-[#0d6e5c] uppercase">
                    {lang === "id" ? "Refleksi Singkat" : "Quick Concept Check"}
                  </h2>
                  <p className="text-sm font-medium leading-relaxed text-[#102a24]">
                    {activeModule.quickCheck.question[lang]}
                  </p>
                  <div className="space-y-2">
                    {activeModule.quickCheck.options.map((opt) => {
                      const picked = selectedOption === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          onClick={() =>
                            setSelectedAnswers((prev) => ({
                              ...prev,
                              [activeModule.id]: opt.id,
                            }))
                          }
                          aria-pressed={picked}
                          className={`w-full rounded-xl border p-3 text-left text-xs leading-relaxed transition sm:text-sm ${
                            picked
                              ? "border-[#0d6e5c] bg-[#e6f4f1] font-semibold text-[#102a24]"
                              : "border-[#d5e2df] bg-[#f8fbfa] text-[#102a24] hover:bg-[#f4f7f6]"
                          }`}
                        >
                          {opt.text[lang]}
                        </button>
                      );
                    })}
                  </div>

                  {selectedOption && (
                    <div
                      role="status"
                      className={`flex items-start gap-2 rounded-xl border p-3 text-xs leading-relaxed ${
                        isCorrect
                          ? "border-emerald-300 bg-emerald-50 text-emerald-950"
                          : "border-rose-300 bg-rose-50 text-rose-950"
                      }`}
                    >
                      {isCorrect ? (
                        <CheckCircle2
                          className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700"
                          aria-hidden="true"
                        />
                      ) : (
                        <XCircle
                          className="mt-0.5 h-4 w-4 shrink-0 text-rose-700"
                          aria-hidden="true"
                        />
                      )}
                      <span>
                        {isCorrect
                          ? activeModule.quickCheck.explanation[lang]
                          : lang === "id"
                            ? "Belum tepat — coba amati kembali animasi 3D dan jumlah ion pada tahap proses."
                            : "Not quite — inspect the 3D animation and ion counts across the process stages."}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </aside>
        </div>
      </main>

      {!isEmbed && (
        <footer className="border-t border-[#d5e2df] bg-white px-4 py-3 text-center text-xs text-[#4a6660]">
          {lang === "id"
            ? "ChemAR · Media Pembelajaran WebAR Kimia (Android WebXR/Scene Viewer & iOS Quick Look)"
            : "ChemAR · Chemistry WebAR Learning Media (Android WebXR/Scene Viewer & iOS Quick Look)"}
        </footer>
      )}

      <MoodleEmbedDialog
        open={moodleOpen}
        onClose={() => setMoodleOpen(false)}
        activeModule={activeModule}
        lang={lang}
      />
    </div>
  );
}

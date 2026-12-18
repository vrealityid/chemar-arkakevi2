export type Lang = "id" | "en";

export interface BilingualText {
  id: string;
  en: string;
}

export interface ProcessStage {
  id: string;
  timeSeconds: number;
  label: BilingualText;
  description: BilingualText;
  cameraOrbit?: string;
  cameraTarget?: string;
  cameraLabel?: BilingualText;
}

export interface AtomLegendItem {
  symbol: string;
  color: string;
  label: BilingualText;
}

export interface QuickCheckItem {
  question: BilingualText;
  options: { id: string; text: BilingualText }[];
  correctId: string;
  explanation: BilingualText;
}

export interface ChemistryModule {
  id: "ar1" | "ar2" | "ar3" | "ar4";
  code: string;
  shortTitle: BilingualText;
  title: BilingualText;
  subtitle: BilingualText;
  durationSeconds: number;
  glbPath: string;
  usdzPath: string;
  cameraOrbit: string;
  cameraTarget: string;
  macro: BilingualText;
  submicro: BilingualText;
  symbolicEquations: (string | BilingualText)[];
  notes?: BilingualText[];
  stages: ProcessStage[];
  atomLegend: AtomLegendItem[];
  quickCheck: QuickCheckItem;
}

export const CHEMISTRY_MODULES: ChemistryModule[] = [
  {
    id: "ar1",
    code: "AR 1",
    shortTitle: {
      id: "Ionisasi & Elektrolit",
      en: "Ionization & Bulb",
    },
    title: {
      id: "Ionisasi Asam Kuat vs Asam Lemah & Uji Elektrolit",
      en: "Strong vs Weak Acid Ionization & Electrolyte Test",
    },
    subtitle: {
      id: "Pilih AR Asam Kuat (HNO₃) atau Asam Lemah (CH₃COOH) secara terpisah, atau bandingkan keduanya langsung.",
      en: "Choose Strong Acid (HNO₃) or Weak Acid (CH₃COOH) AR individually, or compare both side by side.",
    },
    durationSeconds: 42,
    glbPath: "/models/ar1_acid_dissociation.glb",
    usdzPath: "/models/ar1_acid_dissociation.usdz",
    cameraOrbit: "0deg 74deg 0.96m",
    cameraTarget: "0m 0.15m 0m",
    macro: {
      id: "Pada konsentrasi sama (0,1 M), larutan asam kuat HNO₃ menyalakan lampu alat uji elektrolit hingga 100% terang, sedangkan larutan asam lemah CH₃COOH hanya menyalakan lampu redup (~20%, sebanding dengan pasangan ion bebas ÷ 10). Pengujian dijalankan bergantian antar gelas.",
      en: "At equal concentration (0.1 M), strong acid HNO₃ lights up the electrolyte tester bulb brightly (100%), whereas weak acid CH₃COOH produces only a dim glow (~20%, proportional to free ion pairs ÷ 10). The two beakers run sequentially.",
    },
    submicro: {
      id: "Rangkaian dilengkapi baterai dengan kutub menyesuaikan elektroda (+ kiri, − kanan). Secara bergantian, seluruh 10 molekul HNO₃ (0–21 dtk) terionisasi sempurna menghasilkan 10 pasang ion bebas, sedangkan CH₃COOH (21–42 dtk) tetap 8 utuh dan ~2 pasang (berfluktuasi 1–3) dalam kesetimbangan dinamis (⇌).",
      en: "The circuit includes a polarity-matched battery (+ left, − right). Sequentially, all 10 HNO₃ molecules (0–21 s) ionize completely to 10 free ion pairs, while CH₃COOH (21–42 s) keeps 8 intact and ~2 pairs (fluctuating 1–3) in dynamic equilibrium (⇌).",
    },
    symbolicEquations: [
      {
        id: "HNO₃(aq) → H⁺(aq) + NO₃⁻(aq)   [10 molekul → 10 pasang ion bebas]",
        en: "HNO₃(aq) → H⁺(aq) + NO₃⁻(aq)   [10 molecules → 10 free ion pairs]",
      },
      {
        id: "H₂SO₄(aq) → H⁺(aq) + HSO₄⁻(aq)  ;  HSO₄⁻(aq) ⇌ H⁺(aq) + SO₄²⁻(aq)   [Referensi Worksheet: Asam Diprotik]",
        en: "H₂SO₄(aq) → H⁺(aq) + HSO₄⁻(aq)  ;  HSO₄⁻(aq) ⇌ H⁺(aq) + SO₄²⁻(aq)   [Worksheet Reference: Diprotic Acid]",
      },
      {
        id: "CH₃COOH(aq) ⇌ CH₃COO⁻(aq) + H⁺(aq)   [model terskala 8 utuh : 2 terionisasi]",
        en: "CH₃COOH(aq) ⇌ CH₃COO⁻(aq) + H⁺(aq)   [scaled model 8 intact : 2 ionized]",
      },
    ],
    notes: [
      {
        id: "Model partikel 8:2 adalah skala visual; pada CH₃COOH 0,1 M sebenarnya hanya sekitar ~1,3% molekul yang terionisasi.",
        en: "The 8:2 ratio is a scaled particle model; in real 0.1 M CH₃COOH, only ~1.3% of molecules actually ionize.",
      },
      {
        id: "Ion H⁺(aq) di dalam air sebenarnya berada sebagai ion hidronium H₃O⁺(aq).",
        en: "In aqueous solution, H⁺(aq) actually exists bound to water as hydronium ions H₃O⁺(aq).",
      },
      {
        id: "Ukuran proton bebas H⁺ dibuat lebih kecil daripada atom H kovalen (kation selalu lebih kecil dari atom netralnya), sedangkan molekul air pelarut H₂O ditampilkan berskala sama (104,5°) dengan transparansi halus.",
        en: "Free H⁺ protons are strictly smaller than covalent H atoms (cations are smaller than neutral atoms), while solvent H₂O molecules use the same atomic scale (104.5°) with subtle transparency.",
      },
      {
        id: "Penguji elektrolit di laboratorium umumnya memakai arus bolak-balik (AC); label kutub (+) dan (−) merupakan penyederhanaan visual untuk arah migrasi kation dan anion.",
        en: "Lab electrolyte testers typically use alternating current (AC); the (+) and (−) electrode poles here are a visual simplification to show cation and anion migration.",
      },
    ],
    stages: [
      {
        id: "ar1-s1",
        timeSeconds: 0,
        label: { id: "1. Giliran HNO₃ (0–21 dtk)", en: "1. HNO₃ Turn (0–21 s)" },
        description: {
          id: "0–21 dtk: 10 molekul HNO₃ masuk air, terionisasi sempurna (10 pasang), H⁺ ke (−) & NO₃⁻ ke (+), lampu kiri terang 100%.",
          en: "0–21 s: 10 HNO₃ molecules enter water, ionize completely (10 pairs), H⁺ to (−) & NO₃⁻ to (+), left bulb reaches 100%.",
        },
        cameraOrbit: "-8deg 76deg 0.46m",
        cameraTarget: "-0.155m 0.12m 0m",
        cameraLabel: { id: "Zoom HNO₃", en: "Zoom HNO₃" },
      },
      {
        id: "ar1-s2",
        timeSeconds: 21,
        label: { id: "2. Giliran CH₃COOH (21–33 dtk)", en: "2. CH₃COOH Turn (21–33 s)" },
        description: {
          id: "21–33 dtk: CH₃COOH masuk ke gelas kanan; 8 molekul tetap utuh dan hanya 2 pasang yang terionisasi (lampu redup ~20%).",
          en: "21–33 s: CH₃COOH enters the right beaker; 8 stay intact and only 2 pairs ionize (dim bulb ~20%).",
        },
        cameraOrbit: "8deg 76deg 0.46m",
        cameraTarget: "0.155m 0.12m 0m",
        cameraLabel: { id: "Zoom CH₃COOH", en: "Zoom CH₃COOH" },
      },
      {
        id: "ar1-s3",
        timeSeconds: 33,
        label: { id: "3. Kesetimbangan Dinamis (⇌)", en: "3. Dynamic Equilibrium (⇌)" },
        description: {
          id: "33–42 dtk: HNO₃ tetap terang 100%, sedangkan CH₃COOH berkesetimbangan (~2 pasang, berfluktuasi 1–3, redup ~20%).",
          en: "33–42 s: HNO₃ stays 100% bright while CH₃COOH equilibrates (~2 pairs, fluctuating 1–3, dim ~20%).",
        },
        cameraOrbit: "0deg 74deg 0.96m",
        cameraTarget: "0m 0.15m 0m",
        cameraLabel: { id: "Bandingkan Keduanya", en: "Compare Both" },
      },
    ],
    atomLegend: [
      { symbol: "HNO₃", color: "#3073f0", label: { id: "Molekul HNO₃ utuh (N biru CPK, O merah, H putih; ∠N–O–H 102,2°)", en: "Intact HNO₃ (CPK blue N, red O, white H; ∠N–O–H 102.2°)" } },
      { symbol: "CH₃COOH", color: "#17171c", label: { id: "Molekul CH₃COOH utuh (C hitam, C=O rangkap, metil 109,5°)", en: "Intact CH₃COOH (black C, C=O double bond, 109.5° methyl)" } },
      { symbol: "H⁺ / H₃O⁺", color: "#ff6b0f", label: { id: "Proton / Hidronium bebas (kation lebih kecil dari H netral)", en: "Free Proton / Hydronium (smaller than neutral H)" } },
      { symbol: "NO₃⁻", color: "#3b82f6", label: { id: "Ion Nitrat simetris (resonansi 120°) bermigrasi ke (+)", en: "Symmetric Nitrate (120° resonance) migrating to (+)" } },
      { symbol: "CH₃COO⁻", color: "#334155", label: { id: "Ion Asetat simetris (resonansi) bermigrasi ke (+)", en: "Symmetric Acetate (resonance) migrating to (+)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul Air pelarut 104,5° (skala sama, transparan)", en: "Solvent Water 104.5° (same scale, translucent)" } },
    ],
    quickCheck: {
      question: {
        id: "Mengapa larutan HNO₃ 0,1 M membuat bohlam menyala jauh lebih terang daripada CH₃COOH 0,1 M?",
        en: "Why does 0.1 M HNO₃ light up the bulb much brighter than 0.1 M CH₃COOH?",
      },
      options: [
        {
          id: "a",
          text: {
            id: "HNO₃ terionisasi sempurna sehingga menghasilkan jumlah ion bebas penghantar arus jauh lebih banyak.",
            en: "HNO₃ ionizes completely, producing a much larger number of free charge-carrying ions.",
          },
        },
        {
          id: "b",
          text: {
            id: "Molekul CH₃COOH lebih berat sehingga tidak bisa bergerak di dalam air.",
            en: "CH₃COOH molecules are heavier so they cannot move inside water.",
          },
        },
      ],
      correctId: "a",
      explanation: {
        id: "Tepat! Terang lampu sebanding dengan banyaknya ion bebas yang bermigrasi ke elektroda. Asam kuat terionisasi sempurna (→), sedangkan asam lemah hanya terionisasi sebagian dalam kesetimbangan (⇌).",
        en: "Correct! Bulb brightness scales with the number of free ions migrating to electrodes. Strong acids ionize completely (→), whereas weak acids ionize only partially in equilibrium (⇌).",
      },
    },
  },
  {
    id: "ar2",
    code: "AR 2",
    shortTitle: {
      id: "Transfer Proton",
      en: "Proton Transfer",
    },
    title: {
      id: "Transfer Proton Brønsted–Lowry (HNO₃ + H₂O)",
      en: "Brønsted–Lowry Proton Transfer (HNO₃ + H₂O)",
    },
    subtitle: {
      id: "Visualisasi donor proton (asam) dan akseptor proton (basa) membentuk ion hidronium H₃O⁺.",
      en: "Visualizing proton donor (acid) and proton acceptor (base) forming the hydronium ion H₃O⁺.",
    },
    durationSeconds: 24,
    glbPath: "/models/ar2_bronsted_lowry.glb",
    usdzPath: "/models/ar2_bronsted_lowry.usdz",
    cameraOrbit: "0deg 68deg 0.46m",
    cameraTarget: "0m 0.095m 0m",
    macro: {
      id: "Di dalam air, ion H⁺ tidak berdiri sendiri secara bebas, melainkan langsung berikatan dengan molekul air membentuk ion hidronium (H₃O⁺) yang menyebabkan sifat asam larutan.",
      en: "In aqueous solution, H⁺ ions do not exist isolated; they immediately bond to water molecules to form hydronium ions (H₃O⁺), giving the solution its acidic properties.",
    },
    submicro: {
      id: "Asam mendonorkan proton H⁺ (oranye) menuju atom oksigen (merah) milik H₂O membentuk NO₃⁻ / CH₃COO⁻ dan H₃O⁺ (piramida trigonal 113°). Pilih mode HNO₃ atau CH₃COOH di penampil 3D.",
      en: "The acid donates an H⁺ proton (orange) to H₂O's red oxygen forming NO₃⁻ / CH₃COO⁻ and trigonal pyramidal H₃O⁺ (113°). Switch between HNO₃ and CH₃COOH in the 3D viewer.",
    },
    symbolicEquations: [
      "HNO₃(l) + H₂O(l) → NO₃⁻(aq) + H₃O⁺(aq)",
      "CH₃COOH(l) + H₂O(l) ⇌ CH₃COO⁻(aq) + H₃O⁺(aq)",
      "Asam / Acid (Donor H⁺)   |   Basa / Base (Akseptor H⁺): H₂O",
    ],
    notes: [
      {
        id: "Mode CH₃COOH menampilkan penyederhanaan ilustrasi 1 molekul dengan geometri terverifikasi RDKit MMFF94s (∠C–C=O 126,6°, ∠C–O–H 104,1°); pada 0,1 M sebenarnya hanya ~1,3% yang terionisasi.",
        en: "The CH₃COOH mode shows a 1-molecule illustration with RDKit MMFF94s verified geometry (∠C–C=O 126.6°, ∠C–O–H 104.1°); in real 0.1 M solution, only ~1.3% ionizes.",
      },
      {
        id: "Warna oranye pada 1 atom H di H₃O⁺ berfungsi melacak asal proton yang ditransfer; secara kimia kuantum ketiga ikatan O–H pada H₃O⁺ (simetri C₃ᵥ) identik sepenuhnya.",
        en: "The orange H in H₃O⁺ tracks the transferred proton's origin; chemically all three O–H bonds in H₃O⁺ (C₃ᵥ symmetry) are completely identical.",
      },
      {
        id: "Setelah H⁺ lepas, ion NO₃⁻ (120°, orde ikatan 1⅓) dan CH₃COO⁻ (orde ikatan 1½) mengalami delokalisasi resonansi simetris (cincin biru transparan).",
        en: "Once H⁺ departs, NO₃⁻ (120°, bond order 1⅓) and CH₃COO⁻ (bond order 1½) exhibit symmetric resonance delocalization (translucent blue ring).",
      },
    ],
    stages: [
      {
        id: "ar2-s1",
        timeSeconds: 0.5,
        label: { id: "1. Reaktan Mendekat", en: "1. Reactants Approach" },
        description: {
          id: "Molekul asam (HNO₃ atau CH₃COOH) mendekati molekul air H₂O (sudut 104,5°).",
          en: "The acid molecule (HNO₃ or CH₃COOH) approaches bent H₂O (104.5°).",
        },
      },
      {
        id: "ar2-s2",
        timeSeconds: 7.5,
        label: { id: "2. Transfer Proton (H⁺)", en: "2. Proton (H⁺) Transfer" },
        description: {
          id: "Ikatan O–H putus; proton H⁺ (oranye) berpindah menuju oksigen H₂O.",
          en: "The O–H bond breaks; the orange H⁺ proton transfers to water's oxygen.",
        },
      },
      {
        id: "ar2-s3",
        timeSeconds: 16,
        label: { id: "3. Pasangan Konjugat", en: "3. Conjugate Products" },
        description: {
          id: "Terbentuk basa konjugat (NO₃⁻ / CH₃COO⁻) dan asam konjugat H₃O⁺ (piramida 113°).",
          en: "Conjugate base (NO₃⁻ / CH₃COO⁻) and pyramidal H₃O⁺ (113°) are formed.",
        },
      },
    ],
    atomLegend: [
      { symbol: "HNO₃", color: "#3073f0", label: { id: "Asam Nitrat (N biru CPK, O merah, H putih; ∠N–O–H 102,2°)", en: "Nitric Acid (CPK blue N, red O, white H; ∠N–O–H 102.2°)" } },
      { symbol: "CH₃COOH", color: "#17171c", label: { id: "Asam Asetat (geometri RDKit: C=O 126,6°, metil 109,5°)", en: "Acetic Acid (RDKit geometry: C=O 126.6°, methyl 109.5°)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul Air (O merah, 2 H putih, 104,5°)", en: "Water molecule (red O, 2 white H, 104.5°)" } },
      { symbol: "H⁺", color: "#ff6b0f", label: { id: "Proton yang ditransfer (lebih kecil dari H netral)", en: "Transferred Proton (smaller than neutral H)" } },
      { symbol: "H₃O⁺", color: "#f97316", label: { id: "Ion Hidronium (piramida 113°, 3 ikatan O–H identik)", en: "Hydronium Ion (113° pyramidal, 3 identical O–H bonds)" } },
      { symbol: "NO₃⁻ / CH₃COO⁻", color: "#3b82f6", label: { id: "Basa Konjugat simetris (resonansi π)", en: "Symmetric Conjugate Base (π resonance)" } },
    ],
    quickCheck: {
      question: {
        id: "Pada reaksi HNO₃(l) + H₂O(l) → NO₃⁻(aq) + H₃O⁺(aq), manakah yang bertindak sebagai Basa Brønsted–Lowry?",
        en: "In HNO₃(l) + H₂O(l) → NO₃⁻(aq) + H₃O⁺(aq), which species acts as the Brønsted–Lowry Base?",
      },
      options: [
        { id: "a", text: { id: "HNO₃ (karena melepas H⁺)", en: "HNO₃ (because it loses H⁺)" } },
        { id: "b", text: { id: "H₂O (karena menerima H⁺)", en: "H₂O (because it accepts H⁺)" } },
      ],
      correctId: "b",
      explanation: {
        id: "Benar! Menurut Brønsted–Lowry, basa adalah akseptor (penerima) proton H⁺, sehingga H₂O menjadi H₃O⁺.",
        en: "Right! Under the Brønsted–Lowry definition, a base is a proton (H⁺) acceptor, so H₂O accepts H⁺ to become H₃O⁺.",
      },
    },
  },
  {
    id: "ar3",
    code: "AR 3",
    shortTitle: {
      id: "Reaksi CaCO₃",
      en: "CaCO₃ Reaction",
    },
    title: {
      id: "Reaksi Asam dengan CaCO₃ (Makro → Molekuler)",
      en: "Acid Reaction with CaCO₃ (Macro → Molecular)",
    },
    subtitle: {
      id: "0–8 dtk laju gelembung CO₂ (makroskopik), lalu beralih ke reaksi molekuler CaCO₃(s) + asam yang disederhanakan.",
      en: "0–8 s macroscopic CO₂ bubble rate, then transitions into the simplified molecular CaCO₃(s) + acid reaction.",
    },
    durationSeconds: 24,
    glbPath: "/models/ar3_caco3_reaction.glb",
    usdzPath: "/models/ar3_caco3_reaction.usdz",
    cameraOrbit: "0deg 74deg 0.56m",
    cameraTarget: "0m 0.095m 0m",
    macro: {
      id: "Selama ±8 detik pertama, tabung asam kuat HNO₃ menghasilkan gelembung gas CO₂ jauh lebih cepat dan melimpah daripada CH₃COOH. Pilih reaksi satu per satu (HNO₃ atau CH₃COOH) atau bandingkan keduanya.",
      en: "During the first ~8 seconds, strong acid HNO₃ evolves CO₂ gas bubbles much faster and more abundantly than CH₃COOH. Inspect each reaction individually (HNO₃ or CH₃COOH) or compare both.",
    },
    submicro: {
      id: "Setelah 8 detik, tampilan menunjukkan kontras laju pelarutan 4 : 1 (sama-sama 8 satuan asam awal, ∑q = 0): pada HNO₃ (8 H⁺ bebas), 4 gelombang reaksi cepat mengikis habis seluruh 4/4 unit kisi CaCO₃(s) lapis demi lapis via H₂CO₃ → 4 CO₂(g)↑ beruntun! Pada CH₃COOH (6 utuh, hanya 2 H⁺ bebas), hanya 1 gelombang lambat mengikis 1/4 unit sehingga 75% kristal masih utuh padat.",
      en: "After 8 s, the view shows a stark 4 : 1 dissolution-rate contrast (equal 8 initial acid units, ∑q = 0): in HNO₃ (8 free H⁺), 4 rapid waves erode all 4/4 CaCO₃(s) crystal units layer-by-layer via H₂CO₃ → 4 consecutive CO₂(g)↑! In CH₃COOH (6 intact, only 2 free H⁺), only 1 slow wave erodes 1/4 unit, leaving 75% of the solid crystal intact.",
    },
    symbolicEquations: [
      "CaCO₃(s) + 2 HNO₃(aq) → Ca(NO₃)₂(aq) + [H₂CO₃(aq)] → Ca(NO₃)₂(aq) + H₂O(l) + CO₂(g)↑",
      "CaCO₃(s) + 2 CH₃COOH(aq) → Ca(CH₃COO)₂(aq) + [H₂CO₃(aq)] → Ca(CH₃COO)₂(aq) + H₂O(l) + CO₂(g)↑",
      "Ionik bersih: CaCO₃(s) + 2 H⁺(aq) → Ca²⁺(aq) + H₂CO₃(aq) → Ca²⁺(aq) + H₂O(l) + CO₂(g)↑",
    ],
    notes: [
      {
        id: "Ini BUKAN sublimasi (perubahan fisika padat → gas zat sama), melainkan penguraian & pelarutan kimia heterogen di permukaan kristal: lapisan atas CaCO₃(s) bereaksi lapis demi lapis membentuk intermediat H₂CO₃ lalu terurai menjadi H₂O + CO₂(g)↑, sedangkan lapisan dalam tetap padat sampai permukaannya tersentuh asam.",
        en: "This is NOT sublimation (a physical solid → gas change of the same substance), but heterogeneous surface chemical dissolution: upper CaCO₃(s) layers react step-by-step through an H₂CO₃ intermediate into H₂O + CO₂(g)↑, while inner layers remain solid until exposed to acid.",
      },
      {
        id: "Pada molaritas dan volume sama, total gas CO₂ akhir yang dihasilkan HNO₃ dan CH₃COOH sebenarnya SAMA (kesetimbangan Le Chatelier terus mengionisasi CH₃COOH utuh saat H⁺ habis); yang berbeda adalah LAJU pengikisan permukaan & pembentukan gelembung.",
        en: "At equal molarity and volume, the final total CO₂ gas volume produced by HNO₃ and CH₃COOH is actually EQUAL (Le Chatelier's principle shifts intact CH₃COOH to keep ionizing); what differs is the surface erosion & bubble evolution RATE.",
      },
      {
        id: "Neraca muatan larutan selalu netral (∑q = 0) dengan 8 satuan asam awal setara: HNO₃ (8 H⁺ + 8 NO₃⁻ → 4 Ca²⁺ + 8 NO₃⁻ + 4 H₂O + 4 CO₂↑) vs CH₃COOH (2 H⁺ + 2 CH₃COO⁻ + 6 CH₃COOH → Ca²⁺ + 2 CH₃COO⁻ + 6 CH₃COOH + H₂O + CO₂↑).",
        en: "Solution charge balance stays strictly neutral (∑q = 0) with equal 8 initial acid units: HNO₃ (8 H⁺ + 8 NO₃⁻ → 4 Ca²⁺ + 8 NO₃⁻ + 4 H₂O + 4 CO₂↑) vs CH₃COOH (2 H⁺ + 2 CH₃COO⁻ + 6 CH₃COOH → Ca²⁺ + 2 CH₃COO⁻ + 6 CH₃COOH + H₂O + CO₂↑).",
      },
    ],
    stages: [
      {
        id: "ar3-s1",
        timeSeconds: 0,
        label: { id: "1. Gelembung CO₂ Makro (0–8 dtk)", en: "1. Macro CO₂ Bubbles (0–8 s)" },
        description: {
          id: "0–8 dtk: Bandingkan derasnya gelembung CO₂ di tabung HNO₃ (kiri, cepat) vs CH₃COOH (kanan, lambat).",
          en: "0–8 s: Compare rapid CO₂ bubbling in HNO₃ (left) vs slow bubbling in CH₃COOH (right).",
        },
        cameraOrbit: "0deg 74deg 0.56m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Tabung Makro", en: "Macro Tubes" },
      },
      {
        id: "ar3-s2",
        timeSeconds: 10.5,
        label: { id: "2. Laju Molekuler Serentak (8–16 dtk)", en: "2. Side-by-Side Molecular Rate (8–16 s)" },
        description: {
          id: "8–16 dtk: Amati serentak kiri vs kanan! HNO₃ (kiri) sudah meluncurkan 3 gelombang pengikisan (3 CO₂↑), sedangkan CH₃COOH (kanan) baru memulai 1 reaksi lambat.",
          en: "8–16 s: Watch both lanes side by side! HNO₃ (left) already fires 3 rapid erosion waves (3 CO₂↑), while CH₃COOH (right) barely begins 1 slow reaction.",
        },
        cameraOrbit: "0deg 72deg 0.62m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Bandingkan Laju 4:1", en: "Compare 4:1 Rate" },
      },
      {
        id: "ar3-s3",
        timeSeconds: 19.0,
        label: { id: "3. Hasil Akhir Pengikisan (16–24 dtk)", en: "3. Erosion Contrast Result (16–24 s)" },
        description: {
          id: "16–24 dtk: Kristal kiri (HNO₃) habis terkikis 4/4 (4 CO₂↑), sedangkan kristal kanan (CH₃COOH) masih utuh 3/4 (baru 1 CO₂↑).",
          en: "16–24 s: Left crystal (HNO₃) is 4/4 eroded (4 CO₂↑), while right crystal (CH₃COOH) stays 3/4 intact (only 1 CO₂↑).",
        },
        cameraOrbit: "0deg 72deg 0.62m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Hasil 4/4 vs 1/4", en: "Result 4/4 vs 1/4" },
      },
    ],
    atomLegend: [
      { symbol: "CaCO₃(s)", color: "#edeae0", label: { id: "Kisi kristal Kalsit (terkikis lapis demi lapis dari permukaan)", en: "Calcite crystal lattice (erodes layer-by-layer from surface)" } },
      { symbol: "H₂CO₃", color: "#f59e0b", label: { id: "Intermediat Asam Karbonat tak stabil (→ H₂O + CO₂↑)", en: "Unstable Carbonic Acid intermediate (→ H₂O + CO₂↑)" } },
      { symbol: "Ca²⁺", color: "#aeb8c2", label: { id: "Ion Kalsium (abu metal, bergerak bebas saat larut)", en: "Calcium Ion (silver-grey metal, free when dissolved)" } },
      { symbol: "H⁺", color: "#ff6b0f", label: { id: "Proton penyerang dari asam (skala < H netral)", en: "Attacking acid proton (smaller than neutral H)" } },
      { symbol: "NO₃⁻ / CH₃COO⁻", color: "#3073f0", label: { id: "Anion resonansi bebas bergerak (∑q = 0)", en: "Freely moving resonance anions (∑q = 0)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul Air hasil reaksi (104,5°)", en: "Product Water (104.5°)" } },
      { symbol: "CO₂(g)", color: "#17171c", label: { id: "Gas Karbon Dioksida linear (O=C=O, 180°)", en: "Linear CO₂ gas (O=C=O, 180°)" } },
    ],
    quickCheck: {
      question: {
        id: "Apa penyebab gelembung CO₂ terbentuk lebih cepat pada reaksi CaCO₃ dengan HNO₃ 0,1 M dibanding CH₃COOH 0,1 M?",
        en: "Why do CO₂ bubbles form faster when CaCO₃ reacts with 0.1 M HNO₃ compared to 0.1 M CH₃COOH?",
      },
      options: [
        {
          id: "a",
          text: {
            id: "Konsentrasi ion H⁺ bebas di HNO₃ lebih tinggi karena disosiasi sempurna.",
            en: "Free H⁺ ion concentration is higher in HNO₃ due to complete dissociation.",
          },
        },
        {
          id: "b",
          text: {
            id: "CH₃COOH tidak bereaksi sama sekali dengan CaCO₃.",
            en: "CH₃COOH does not react with CaCO₃ at all.",
          },
        },
      ],
      correctId: "a",
      explanation: {
        id: "Benar! Baik asam kuat maupun asam lemah bereaksi dengan CaCO₃, tetapi konsentrasi H⁺ bebas yang tinggi pada asam kuat mempercepat laju pembentukan gas CO₂.",
        en: "Correct! Both strong and weak acids react with CaCO₃, but the higher free H⁺ concentration in strong acids drives a faster CO₂ evolution rate.",
      },
    },
  },
  {
    id: "ar4",
    code: "AR 4",
    shortTitle: {
      id: "Titrasi BTB",
      en: "BTB Titration",
    },
    title: {
      id: "Titrasi Asam–Basa dengan Indikator Bromtimol Biru",
      en: "Acid–Base Titration with Bromothymol Blue",
    },
    subtitle: {
      id: "Visualisasi spesies molekul (H₃O⁺, NO₃⁻, Na⁺, OH⁻, H₂O, HIn/In⁻) dan perubahan warna larutan di 4 tahap.",
      en: "Molecular species (H₃O⁺, NO₃⁻, Na⁺, OH⁻, H₂O, HIn/In⁻) and indicator color shift across 4 stages.",
    },
    durationSeconds: 42,
    glbPath: "/models/ar4_titration_btb.glb",
    usdzPath: "/models/ar4_titration_btb.usdz",
    cameraOrbit: "16deg 76deg 1.18m",
    cameraTarget: "0m 0.22m 0m",
    macro: {
      id: "Penambahan NaOH dari buret ke labu Erlenmeyer berisi HNO₃ + Bromtimol biru (BTB) mengikuti kurva titrasi sigmoidal: larutan tetap KUNING murni selama tetes 1–4 (pH masih ~1–2), lalu berubah tajam menjadi HIJAU tepat di titik ekuivalen (tetes ke-5, pH ≈ 7), dan BIRU segera setelah kelebihan basa (tetes ke-6 & ke-7, pH > 7,6).",
      en: "Adding NaOH from the burette into the Erlenmeyer flask containing HNO₃ + Bromothymol Blue (BTB) follows a sigmoidal titration curve: the solution stays pure YELLOW across drops 1–4 (pH ~1–2), shifts sharply to GREEN right at the equivalence point (drop 5, pH ≈ 7), and turns BLUE upon excess base (drops 6–7, pH > 7.6).",
    },
    submicro: {
      id: "HNO₃ terionisasi sempurna (5 H₃O⁺ + 5 NO₃⁻, tanpa HNO₃ utuh). Tiap OH⁻ menerima H⁺ dari H₃O⁺ membentuk 2 H₂O baru (volume cairan Erlenmeyer naik perlahan), sementara Na⁺ (ungu CPK) & NO₃⁻ (resonansi simetris) tetap sebagai ion spektator. Struktur 3D BTB menggunakan geometri RDKit MMFF94s (CID 6450) dengan awan elektron π kuning (HIn⁻) → biru (In²⁻).",
      en: "HNO₃ is fully ionized (5 H₃O⁺ + 5 NO₃⁻, no intact HNO₃). Each OH⁻ accepts H⁺ from H₃O⁺ forming 2 new H₂O molecules (Erlenmeyer liquid level rises gently), while Na⁺ (CPK violet) & symmetric NO₃⁻ remain spectators. The 3D BTB structure uses RDKit MMFF94s geometry (CID 6450) with yellow (HIn⁻) → blue (In²⁻) π-conjugation clouds.",
    },
    symbolicEquations: [
      {
        id: "Persamaan molekuler: HNO₃(aq) + NaOH(aq) → NaNO₃(aq) + H₂O(l)",
        en: "Molecular equation: HNO₃(aq) + NaOH(aq) → NaNO₃(aq) + H₂O(l)",
      },
      {
        id: "Ionik bersih: H₃O⁺(aq) + OH⁻(aq) → 2 H₂O(l)",
        en: "Net ionic: H₃O⁺(aq) + OH⁻(aq) → 2 H₂O(l)",
      },
      {
        id: "Indikator BTB (presisi muatan sulfonat): HIn⁻(aq, kuning) + OH⁻(aq) ⇌ In²⁻(aq, biru) + H₂O(l)",
        en: "BTB indicator (sulfonate-accurate): HIn⁻(aq, yellow) + OH⁻(aq) ⇌ In²⁻(aq, blue) + H₂O(l)",
      },
    ],
    notes: [
      {
        id: "Kurva titrasi asam kuat–basa kuat bersifat sigmoidal: pada 80% netralisasi (tetes ke-4), pH masih ~2,0 sehingga BTB (rentang pH 6,0–7,6; pKa ≈ 7,1) tetap kuning murni hingga menjelang titik ekuivalen.",
        en: "Strong acid–strong base titration curves are sigmoidal: at 80% neutralization (drop 4), pH is still ~2.0, so BTB (transition pH 6.0–7.6; pKa ≈ 7.1) stays pure yellow until approaching equivalence.",
      },
      {
        id: "Gugus sulfonat (–SO₃⁻) pada cincin fenil ketiga BTB sudah terdeprotonasi sejak pH < 1, sehingga spesies kuning tepatnya adalah HIn⁻ dan spesies biru kuinonoid adalah In²⁻ (sering disingkat HIn / In⁻ di tingkat SMA).",
        en: "The sulfonate group (–SO₃⁻) on BTB's third phenyl ring is already deprotonated above pH 1, so the yellow form is accurately HIn⁻ and the blue quinonoid form is In²⁻ (often abbreviated HIn / In⁻ in introductory classes).",
      },
      {
        id: "Hitungan 'H₂O (baru)' pada HUD hanya menghitung molekul air yang baru terbentuk dari reaksi netralisasi (pelarut air H₂O selalu melimpah ~55,5 M sejak awal).",
        en: "The 'H₂O (formed)' counter tracks only water molecules newly produced by neutralization (solvent H₂O is always abundant at ~55.5 M from the start).",
      },
      {
        id: "Warna atom BTB mengikuti standar CPK (C hitam, O merah, S kuning, Br merah-cokelat, H putih), sedangkan selubung transparan kuning/biru menunjukkan perubahan konjugasi awan elektron π penyebab warna.",
        en: "BTB atoms follow CPK colors (black C, red O, yellow S, dark-red Br, white H), while the translucent yellow/blue envelope illustrates the π-electron conjugation shift responsible for color.",
      },
    ],
    stages: [
      {
        id: "ar4-s1",
        timeSeconds: 0,
        label: { id: "A. Asam — Kuning Murni", en: "A. Acidic — Pure Yellow" },
        description: {
          id: "0–10,5 dtk: Labu Erlenmeyer berisi 5 H₃O⁺ & 5 NO₃⁻ bebas (pH ~1); buret berisi 8 Na⁺ (ungu) & 8 OH⁻ berskala 1:1. BTB berupa HIn⁻ kuning.",
          en: "0–10.5 s: Erlenmeyer holds 5 free H₃O⁺ & 5 NO₃⁻ (pH ~1); burette holds 8 Na⁺ (violet) & 8 OH⁻ at 1:1 scale. BTB is yellow HIn⁻.",
        },
        cameraOrbit: "14deg 76deg 0.46m",
        cameraTarget: "0m 0.072m 0m",
        cameraLabel: { id: "Zoom Labu Asam", en: "Zoom Acid Flask" },
      },
      {
        id: "ar4-s2",
        timeSeconds: 10.5,
        label: { id: "B. Netralisasi (Tetes 1–5)", en: "B. Neutralization (Drops 1–5)" },
        description: {
          id: "10,5–22,5 dtk: Tetes 1–4 mempertahankan kuning murni (pH ~1–2); saat tetes ke-5 masuk, pH melonjak sigmoidal menuju hijau & 10 H₂O baru terbentuk.",
          en: "10.5–22.5 s: Drops 1–4 stay pure yellow (pH ~1–2); as drop 5 enters, pH jumps sigmoidally toward green and 10 new H₂O form.",
        },
        cameraOrbit: "8deg 76deg 0.38m",
        cameraTarget: "0m 0.265m 0m",
        cameraLabel: { id: "Zoom Buret (Na⁺/OH⁻)", en: "Zoom Burette (Na⁺/OH⁻)" },
      },
      {
        id: "ar4-s3",
        timeSeconds: 22.5,
        label: { id: "C. Ekuivalen — Hijau", en: "C. Equivalence — Green" },
        description: {
          id: "22,5–30 dtk: 5 H₃O⁺ tepat ternetralkan (H₃O⁺ = 0, OH⁻ bebas = 0, H₂O baru = 10, Na⁺ = 5, NO₃⁻ = 5; buret tersisa 3 pasang, BTB hijau 1:1).",
          en: "22.5–30 s: 5 H₃O⁺ neutralized (free H₃O⁺ = 0, OH⁻ = 0, new H₂O = 10, Na⁺ = 5, NO₃⁻ = 5; 3 pairs left in burette, green 1:1 BTB).",
        },
        cameraOrbit: "10deg 76deg 0.46m",
        cameraTarget: "0m 0.075m 0m",
        cameraLabel: { id: "Zoom Titik Ekuivalen", en: "Zoom Equivalence" },
      },
      {
        id: "ar4-s4",
        timeSeconds: 33.5,
        label: { id: "D. Basa Berlebih — Biru", en: "D. Excess Base — Blue" },
        description: {
          id: "30–42 dtk: Tetes ke-6 & ke-7 masuk (buret tersisa 1 pasang). Di labu ada 2 OH⁻ bebas & 7 Na⁺; HIn⁻ → In²⁻ mengubah larutan jadi biru tajam.",
          en: "30–42 s: Drops 6 & 7 enter (1 pair left in burette). Flask holds 2 free OH⁻ & 7 Na⁺; HIn⁻ → In²⁻ turns the solution sharply blue.",
        },
        cameraOrbit: "10deg 76deg 0.46m",
        cameraTarget: "0m 0.075m 0m",
        cameraLabel: { id: "Zoom Basa Berlebih", en: "Zoom Excess Base" },
      },
    ],
    atomLegend: [
      { symbol: "H₃O⁺", color: "#ff6b0f", label: { id: "Ion Hidronium (O merah, 2 H putih, 1 H⁺ pelacak oranye)", en: "Hydronium Ion (red O, 2 white H, 1 orange tracker H⁺)" } },
      { symbol: "OH⁻", color: "#e02426", label: { id: "Ion Hidroksida linear (O merah – H putih)", en: "Linear Hydroxide Ion (red O – white H)" } },
      { symbol: "H₂O", color: "#fb7185", label: { id: "Molekul Air hasil netralisasi (bengkok 104,5°)", en: "Neutralization Water (bent 104.5°)" } },
      { symbol: "Na⁺", color: "#9457eb", label: { id: "Ion Natrium (ungu standar CPK)", en: "Sodium Ion (CPK standard violet)" } },
      { symbol: "NO₃⁻", color: "#3073f0", label: { id: "Ion Nitrat simetris (N biru CPK + 3 O merah, resonansi 120°)", en: "Symmetric Nitrate Ion (CPK blue N + 3 red O, 120° resonance)" } },
      { symbol: "HIn⁻ / In²⁻", color: "#f5c219", label: { id: "Indikator BTB RDKit 3D (awan π kuning → biru)", en: "RDKit 3D BTB Indicator (yellow → blue π-cloud)" } },
    ],
    quickCheck: {
      question: {
        id: "Pada tahap D saat warna larutan berubah menjadi BIRU, apa penyebab perubahan warna tersebut di level molekul?",
        en: "In Stage D when the solution turns BLUE, what causes the color change at the molecular level?",
      },
      options: [
        {
          id: "a",
          text: {
            id: "Kelebihan OH⁻ melepas proton dari HIn menjadi In⁻ (–O⁻) dengan struktur konjugasi yang berubah.",
            en: "Excess OH⁻ deprotonates HIn into In⁻ (–O⁻) with a shifted conjugated structure.",
          },
        },
        {
          id: "b",
          text: {
            id: "Ion Na⁺ bereaksi langsung dengan NO₃⁻ membentuk endapan biru.",
            en: "Na⁺ ions react directly with NO₃⁻ to form a blue precipitate.",
          },
        },
      ],
      correctId: "a",
      explanation: {
        id: "Tepat! Kelebihan OH⁻ menggeser kesetimbangan indikator BTB ke bentuk In⁻ yang memiliki konjugasi berbeda sehingga menyerap/memantulkan warna biru.",
        en: "Correct! Excess OH⁻ shifts the BTB indicator equilibrium to the In⁻ form whose altered conjugation produces the blue color.",
      },
    },
  },
];

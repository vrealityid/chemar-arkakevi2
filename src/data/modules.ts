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
      id: "Gunakan saklar ON/OFF untuk membandingkan kondisi larutan sebelum dan sesudah dialiri arus listrik pada HNO₃ (asam kuat) dan CH₃COOH (asam lemah).",
      en: "Toggle the ON/OFF switch to compare HNO₃ (strong acid) and CH₃COOH (weak acid) before and after closing the circuit.",
    },
    durationSeconds: 42,
    glbPath: "/models/ar1_acid_dissociation.glb",
    usdzPath: "/models/ar1_acid_dissociation.usdz",
    cameraOrbit: "0deg 74deg 0.96m",
    cameraTarget: "0m 0.15m 0m",
    macro: {
      id: "Saat saklar masih MATI (OFF), lampu tetap padam meskipun asam sudah terionisasi di air. Saat saklar DINYALAKAN (ON) pada konsentrasi sama (0,1 M), asam kuat HNO₃ menyalakan lampu terang (100%), sedangkan asam lemah CH₃COOH hanya menyalakan lampu redup (~20%).",
      en: "While the switch is OFF, the bulb stays off even though acid ionization occurs in water. When turned ON at equal concentration (0.1 M), strong acid HNO₃ lights the bulb brightly (100%), whereas weak acid CH₃COOH produces only a dim glow (~20%).",
    },
    submicro: {
      id: "Di dalam air, H⁺ tidak berdiri sendiri melainkan langsung berikatan dengan H₂O (menempel dulu baru lepas) membentuk [H₃O]⁺. Saat saklar OFF, transfer proton tetap berlangsung dan seluruh ion tersebar acak. Saat saklar ON, kation [H₃O]⁺ bermigrasi menuju elektroda (−) dan anion [NO₃]⁻ / [CH₃COO]⁻ menuju elektroda (+).",
      en: "In water, H⁺ never stands alone; it bonds with H₂O (contact before release) to form [H₃O]⁺. While the switch is OFF, proton transfer still occurs and ions stay randomly dispersed. When switched ON, [H₃O]⁺ migrates to the (−) electrode and [NO₃]⁻ / [CH₃COO]⁻ migrates to (+).",
    },
    symbolicEquations: [
      {
        id: "HNO₃(aq) + H₂O(l) → [H₃O]⁺(aq) + [NO₃]⁻(aq)   [terionisasi sempurna]",
        en: "HNO₃(aq) + H₂O(l) → [H₃O]⁺(aq) + [NO₃]⁻(aq)   [complete ionization]",
      },
      {
        id: "H₂SO₄(aq) + H₂O(l) → [H₃O]⁺(aq) + [HSO₄]⁻(aq)  ;  [HSO₄]⁻(aq) + H₂O(l) ⇌ [H₃O]⁺(aq) + [SO₄]²⁻(aq)",
        en: "H₂SO₄(aq) + H₂O(l) → [H₃O]⁺(aq) + [HSO₄]⁻(aq)  ;  [HSO₄]⁻(aq) + H₂O(l) ⇌ [H₃O]⁺(aq) + [SO₄]²⁻(aq)",
      },
      {
        id: "CH₃COOH(aq) + H₂O(l) ⇌ [CH₃COO]⁻(aq) + [H₃O]⁺(aq)   [terionisasi sebagian, tidak sesuai skala]",
        en: "CH₃COOH(aq) + H₂O(l) ⇌ [CH₃COO]⁻(aq) + [H₃O]⁺(aq)   [partial ionization, not to scale]",
      },
    ],
    notes: [
      {
        id: "Jumlah molekul pada visualisasi ini adalah skala model (tidak sesuai skala sesungguhnya); pada CH₃COOH 0,1 M nyata, lebih dari 98% molekul tetap utuh.",
        en: "Particle counts are a visual model (not to scale); in real 0.1 M CH₃COOH, over 98% of molecules remain intact.",
      },
      {
        id: "Ionisasi asam terjadi karena interaksi dengan molekul air, bukan karena saklar listrik. Saklar hanya memicu pergerakan ion terarah menuju elektroda sehingga lampu menyala.",
        en: "Acid ionization happens through interaction with water, not electricity. Closing the switch creates the electric field that drives directed ion migration and lights the bulb.",
      },
      {
        id: "Penguji elektrolit di laboratorium umumnya memakai arus AC; tanda kutub (+) dan (−) merupakan penyederhanaan visual untuk menunjukkan arah migrasi kation dan anion.",
        en: "Lab electrolyte testers typically use AC; the (+) and (−) pole labels are a visual simplification to illustrate cation and anion migration.",
      },
    ],
    stages: [
      {
        id: "ar1-s1",
        timeSeconds: 0,
        label: { id: "1. Ionisasi HNO₃", en: "1. HNO₃ Ionization" },
        description: {
          id: "Molekul HNO₃ bereaksi dengan H₂O membentuk [H₃O]⁺ dan [NO₃]⁻ secara sempurna; saat saklar ON lampu kiri menyala terang.",
          en: "HNO₃ reacts completely with H₂O to form [H₃O]⁺ and [NO₃]⁻; with switch ON the left bulb glows brightly.",
        },
        cameraOrbit: "-8deg 76deg 0.46m",
        cameraTarget: "-0.155m 0.12m 0m",
        cameraLabel: { id: "Zoom HNO₃", en: "Zoom HNO₃" },
      },
      {
        id: "ar1-s2",
        timeSeconds: 21,
        label: { id: "2. Ionisasi CH₃COOH", en: "2. CH₃COOH Ionization" },
        description: {
          id: "Mayoritas CH₃COOH tetap utuh dan hanya sedikit yang membentuk [H₃O]⁺ + [CH₃COO]⁻; saat saklar ON lampu kanan redup.",
          en: "Most CH₃COOH remains intact while only a small fraction forms [H₃O]⁺ + [CH₃COO]⁻; with switch ON the right bulb glows dimly.",
        },
        cameraOrbit: "8deg 76deg 0.46m",
        cameraTarget: "0.155m 0.12m 0m",
        cameraLabel: { id: "Zoom CH₃COOH", en: "Zoom CH₃COOH" },
      },
      {
        id: "ar1-s3",
        timeSeconds: 33,
        label: { id: "3. Perbandingan & Kesetimbangan ⇌", en: "3. Comparison & Equilibrium ⇌" },
        description: {
          id: "HNO₃ tetap terionisasi penuh, sedangkan CH₃COOH berada dalam kesetimbangan dinamis bolak-balik (⇌).",
          en: "HNO₃ remains fully ionized while CH₃COOH stays in dynamic reversible equilibrium (⇌).",
        },
        cameraOrbit: "0deg 74deg 0.96m",
        cameraTarget: "0m 0.15m 0m",
        cameraLabel: { id: "Bandingkan Keduanya", en: "Compare Both" },
      },
    ],
    atomLegend: [
      { symbol: "HNO₃", color: "#3073f0", label: { id: "Asam nitrat (molekul netral)", en: "Nitric acid (neutral molecule)" } },
      { symbol: "CH₃COOH", color: "#17171c", label: { id: "Asam asetat (molekul netral)", en: "Acetic acid (neutral molecule)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul air (netral)", en: "Water molecule (neutral)" } },
      { symbol: "[H₃O]⁺", color: "#e2e8f0", label: { id: "Ion hidronium (berkurung + muatan +)", en: "Hydronium ion (bracketed, + charge)" } },
      { symbol: "[NO₃]⁻", color: "#3b82f6", label: { id: "Ion nitrat (berkurung + muatan −)", en: "Nitrate ion (bracketed, − charge)" } },
      { symbol: "[CH₃COO]⁻", color: "#334155", label: { id: "Ion asetat (berkurung + muatan −)", en: "Acetate ion (bracketed, − charge)" } },
    ],
    quickCheck: {
      question: {
        id: "Mengapa larutan HNO₃ 0,1 M membuat bohlam menyala jauh lebih terang daripada CH₃COOH 0,1 M saat saklar dinyalakan?",
        en: "Why does 0.1 M HNO₃ light up the bulb much brighter than 0.1 M CH₃COOH when the switch is turned ON?",
      },
      options: [
        {
          id: "a",
          text: {
            id: "HNO₃ terionisasi sempurna sehingga menghasilkan jumlah ion bebas ([H₃O]⁺ dan [NO₃]⁻) penghantar arus jauh lebih banyak.",
            en: "HNO₃ ionizes completely, producing far more free charge-carrying ions ([H₃O]⁺ and [NO₃]⁻).",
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
        id: "Tepat! Terang lampu sebanding dengan banyaknya ion bebas yang bermigrasi ke elektroda saat saklar ON. Asam kuat terionisasi sempurna (→), sedangkan asam lemah hanya sebagian (⇌).",
        en: "Correct! Bulb brightness scales with the number of free ions migrating to electrodes when the switch is ON. Strong acids ionize completely (→), whereas weak acids ionize only partially (⇌).",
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
      id: "Penjabaran mekanisme transfer proton 1 molekul: H₂O mendekati asam, menempel dulu baru H lepas membentuk [H₃O]⁺ dan basa konjugat.",
      en: "Close-up single-molecule proton transfer: H₂O approaches the acid, makes contact first, then H transfers to form [H₃O]⁺ and the conjugate base.",
    },
    durationSeconds: 24,
    glbPath: "/models/ar2_bronsted_lowry.glb",
    usdzPath: "/models/ar2_bronsted_lowry.usdz",
    cameraOrbit: "0deg 68deg 0.46m",
    cameraTarget: "0m 0.095m 0m",
    macro: {
      id: "Di dalam air, ion H⁺ tidak pernah berdiri sendiri, melainkan berpindah langsung saat H₂O berkontak dengan molekul asam membentuk ion hidronium [H₃O]⁺.",
      en: "In aqueous solution, H⁺ never exists isolated; it transfers directly upon contact with H₂O to form the hydronium ion [H₃O]⁺.",
    },
    submicro: {
      id: "Molekul H₂O (kanan) bergerak mendekati molekul asam dengan oksigen menghadap atom H asam. Sebelum kontak, H tetap berada pada ikatan O–H asam. Setelah menempel, ikatan lama putus (H mengecil sesaat sebagai H⁺ putih bermuatan +) lalu kembali ke ukuran normal saat membentuk [H₃O]⁺ berkurung siku bersama [NO₃]⁻ / [CH₃COO]⁻.",
      en: "H₂O (right) approaches the acid with its oxygen aimed at the acidic H. Before contact, H stays bonded to the acid. After contact, the old bond breaks (H briefly shrinks as a white H⁺ with + badge) then returns to normal size inside bracketed [H₃O]⁺ alongside [NO₃]⁻ / [CH₃COO]⁻.",
    },
    symbolicEquations: [
      "HNO₃(l) + H₂O(l) → [NO₃]⁻(aq) + [H₃O]⁺(aq)",
      "CH₃COOH(l) + H₂O(l) ⇌ [CH₃COO]⁻(aq) + [H₃O]⁺(aq)",
      "Asam / Acid (Donor H⁺)   |   Basa / Base (Akseptor H⁺): H₂O",
    ],
    notes: [
      {
        id: "Mode CH₃COOH menampilkan ilustrasi 1 molekul untuk memperjelas reaksi bolak-balik (⇌); dalam larutan 0,1 M nyata, mayoritas (>90%) partikel tetap berupa molekul CH₃COOH utuh.",
        en: "The CH₃COOH mode shows a 1-molecule illustration of reversibility (⇌); in real 0.1 M solution, the vast majority (>90%) remains intact CH₃COOH.",
      },
      {
        id: "Semua atom H berwarna putih dengan ukuran identik saat terikat dalam molekul/ion (3,0), dan hanya mengecil sesaat (0,5) saat momen lepas sebagai proton H⁺.",
        en: "All bonded H atoms are white with identical size (3.0), shrinking only momentarily (0.5) at the exact release point as H⁺.",
      },
      {
        id: "Tanda kurung siku [ ... ] dengan satu label muatan menunjukkan bahwa muatan ion tersebar pada keseluruhan struktur ion poliatomik.",
        en: "Square brackets [ ... ] with a single charge badge show that the charge belongs to the polyatomic ion as a whole.",
      },
    ],
    stages: [
      {
        id: "ar2-s1",
        timeSeconds: 0.5,
        label: { id: "1. H₂O Mendekati Asam", en: "1. H₂O Approaches Acid" },
        description: {
          id: "Molekul H₂O dari kanan bergerak mendekati molekul asam sementara atom H tetap berada di dalam ikatan O–H asam.",
          en: "H₂O moves from the right toward the acid while H remains covalently bonded to the acid.",
        },
      },
      {
        id: "ar2-s2",
        timeSeconds: 8.5,
        label: { id: "2. Menempel & Transfer Proton", en: "2. Contact & Proton Transfer" },
        description: {
          id: "Oksigen H₂O menempel dulu ke atom H, lalu ikatan lama putus (H mengecil sesaat sebagai H⁺) dan membentuk ikatan baru.",
          en: "Water's oxygen contacts H first, then the old bond breaks (H briefly shrinks as H⁺) and the new bond locks in.",
        },
      },
      {
        id: "ar2-s3",
        timeSeconds: 16,
        label: { id: "3. Pasangan Ion Konjugat", en: "3. Conjugate Ion Products" },
        description: {
          id: "Terbentuk [NO₃]⁻ / [CH₃COO]⁻ dan [H₃O]⁺ berkurung siku dengan muatan masing-masing, lalu bergerak menjauh.",
          en: "Bracketed [NO₃]⁻ / [CH₃COO]⁻ and [H₃O]⁺ form with their charge badges and drift apart.",
        },
      },
    ],
    atomLegend: [
      { symbol: "HNO₃", color: "#3073f0", label: { id: "Asam nitrat (molekul netral)", en: "Nitric acid (neutral molecule)" } },
      { symbol: "CH₃COOH", color: "#17171c", label: { id: "Asam asetat (molekul netral)", en: "Acetic acid (neutral molecule)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul air (netral)", en: "Water molecule (neutral)" } },
      { symbol: "H⁺", color: "#f8fafc", label: { id: "Proton saat transfer sesaat (mengecil + muatan +)", en: "Momentary transferred proton (shrunk, + charge)" } },
      { symbol: "[H₃O]⁺", color: "#e2e8f0", label: { id: "Ion hidronium (berkurung + muatan +)", en: "Hydronium ion (bracketed, + charge)" } },
      { symbol: "[NO₃]⁻ / [CH₃COO]⁻", color: "#3b82f6", label: { id: "Basa konjugat (berkurung + muatan −)", en: "Conjugate base (bracketed, − charge)" } },
    ],
    quickCheck: {
      question: {
        id: "Pada reaksi HNO₃(l) + H₂O(l) → [NO₃]⁻(aq) + [H₃O]⁺(aq), manakah yang bertindak sebagai Basa Brønsted–Lowry?",
        en: "In HNO₃(l) + H₂O(l) → [NO₃]⁻(aq) + [H₃O]⁺(aq), which species acts as the Brønsted–Lowry Base?",
      },
      options: [
        { id: "a", text: { id: "HNO₃ (karena melepas H⁺)", en: "HNO₃ (because it loses H⁺)" } },
        { id: "b", text: { id: "H₂O (karena menerima H⁺)", en: "H₂O (because it accepts H⁺)" } },
      ],
      correctId: "b",
      explanation: {
        id: "Benar! Menurut Brønsted–Lowry, basa adalah akseptor (penerima) proton H⁺, sehingga H₂O menerima H⁺ membentuk [H₃O]⁺.",
        en: "Right! Under the Brønsted–Lowry definition, a base is a proton (H⁺) acceptor, so H₂O accepts H⁺ to become [H₃O]⁺.",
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
      id: "Pengamatan laju gelembung CO₂ pada tabung reaksi, dilanjutkan tampilan molekuler reaksi [H₃O]⁺ dengan [CO₃]²⁻ dan hidrasi Ca²⁺ oleh H₂O.",
      en: "Macroscopic CO₂ bubble-rate observation followed by molecular [H₃O]⁺ reaction with [CO₃]²⁻ and H₂O hydration of Ca²⁺.",
    },
    durationSeconds: 24,
    glbPath: "/models/ar3_caco3_reaction.glb",
    usdzPath: "/models/ar3_caco3_reaction.usdz",
    cameraOrbit: "0deg 74deg 0.56m",
    cameraTarget: "0m 0.095m 0m",
    macro: {
      id: "Tabung asam kuat HNO₃ menghasilkan gelembung gas CO₂ jauh lebih cepat dan melimpah daripada CH₃COOH. Pilih reaksi satu per satu (HNO₃ atau CH₃COOH) atau bandingkan keduanya.",
      en: "Strong acid HNO₃ evolves CO₂ gas bubbles much faster and more abundantly than CH₃COOH. Inspect each reaction individually or compare both side by side.",
    },
    submicro: {
      id: "Pada skala molekuler, 2 ion [H₃O]⁺ menyerang oksigen dari [CO₃]²⁻ secara bertahap: membentuk ion perantara [HCO₃]⁻ lalu molekul netral H₂CO₃, yang kemudian terurai menjadi gas CO₂(g)↑ dan H₂O(l). Sementara itu, molekul H₂O mengelilingi ion Ca²⁺ (silver doff, 2+) dengan sisi atom O menghadap Ca²⁺ lalu membawanya lepas dari kristal. Pada AR 3B, ditampilkan 4 molekul CH₃COOH utuh agar tampilan tetap lega.",
      en: "At molecular scale, two [H₃O]⁺ ions protonate [CO₃]²⁻ oxygens sequentially via [HCO₃]⁻ to form neutral H₂CO₃, which decomposes into rising CO₂(g)↑ and H₂O(l). Meanwhile, solvent H₂O surrounds matte silver-grey Ca²⁺ (2+) with oxygen atoms facing Ca²⁺ and carries it away from the crystal. AR 3B shows 4 intact CH₃COOH molecules for visual clarity.",
    },
    symbolicEquations: [
      "Tahap 1: [CO₃]²⁻(s) + [H₃O]⁺(aq) → [HCO₃]⁻(aq) + H₂O(l)",
      "Tahap 2: [HCO₃]⁻(aq) + [H₃O]⁺(aq) → H₂CO₃(aq) + H₂O(l)",
      "Tahap 3: H₂CO₃(aq) → CO₂(g)↑ + H₂O(l)   |   Ca²⁺(s) + n H₂O(l) → [Ca(H₂O)ₙ]²⁺(aq)",
    ],
    notes: [
      {
        id: "Ion Ca²⁺ bermuatan positif (2+) sehingga tidak ditarik oleh [H₃O]⁺ (+), melainkan dihidrasi dan dibawa lepas oleh molekul H₂O melalui sisi atom O yang bermuatan parsial negatif (δ⁻).",
        en: "Positively charged Ca²⁺ (2+) is repelled by [H₃O]⁺ (+); instead, polar H₂O molecules orient their partially negative oxygen atoms toward Ca²⁺ to hydrate and detach it.",
      },
      {
        id: "Pembentukan H₂CO₃ terjadi lewat dua transfer proton berurutan ([CO₃]²⁻ → [HCO₃]⁻ → H₂CO₃) sebelum terurai menjadi gas CO₂ linear dan H₂O.",
        en: "Carbonic acid H₂CO₃ forms via two sequential proton transfers ([CO₃]²⁻ → [HCO₃]⁻ → H₂CO₃) before splitting into linear CO₂ gas and H₂O.",
      },
      {
        id: "Ion penonton [NO₃]⁻ dan [CH₃COO]⁻ tetap bebas bergerak di larutan dengan neraca muatan netral (∑q = 0).",
        en: "Spectator anions [NO₃]⁻ and [CH₃COO]⁻ remain free in solution while maintaining strict charge neutrality (∑q = 0).",
      },
    ],
    stages: [
      {
        id: "ar3-s1",
        timeSeconds: 0,
        label: { id: "1. Gelembung CO₂ Makro", en: "1. Macro CO₂ Bubbles" },
        description: {
          id: "Bandingkan derasnya gelembung CO₂ di tabung HNO₃ (kiri, cepat) vs CH₃COOH (kanan, lambat).",
          en: "Compare rapid CO₂ bubbling in HNO₃ (left) vs slow bubbling in CH₃COOH (right).",
        },
        cameraOrbit: "0deg 74deg 0.56m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Tabung Makro", en: "Macro Tubes" },
      },
      {
        id: "ar3-s2",
        timeSeconds: 10.5,
        label: { id: "2. Protonasi [HCO₃]⁻ → H₂CO₃ & Hidrasi Ca²⁺", en: "2. [HCO₃]⁻ → H₂CO₃ & Ca²⁺ Hydration" },
        description: {
          id: "[H₃O]⁺ menyerang O pada [CO₃]²⁻ membentuk [HCO₃]⁻ lalu H₂CO₃; H₂O (sisi O) mengelilingi dan membawa Ca²⁺ lepas.",
          en: "[H₃O]⁺ attacks [CO₃]²⁻ oxygens via [HCO₃]⁻ to H₂CO₃; H₂O (O-side) surrounds and carries Ca²⁺ away.",
        },
        cameraOrbit: "0deg 72deg 0.62m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Bandingkan Laju 4:1", en: "Compare 4:1 Rate" },
      },
      {
        id: "ar3-s3",
        timeSeconds: 19.0,
        label: { id: "3. Penguraian CO₂↑ & Hasil Kontras", en: "3. CO₂↑ Decomposition & Contrast" },
        description: {
          id: "H₂CO₃ terurai menjadi gas CO₂↑ dan H₂O. Kristal pada HNO₃ terkikis 4/4, sedangkan pada CH₃COOH baru 1/4.",
          en: "H₂CO₃ decomposes into rising CO₂↑ and H₂O. Crystal erodes 4/4 in HNO₃ vs only 1/4 in CH₃COOH.",
        },
        cameraOrbit: "0deg 72deg 0.62m",
        cameraTarget: "0m 0.095m 0m",
        cameraLabel: { id: "Hasil 4/4 vs 1/4", en: "Result 4/4 vs 1/4" },
      },
    ],
    atomLegend: [
      { symbol: "[CO₃]²⁻", color: "#17171c", label: { id: "Ion karbonat dalam padatan CaCO₃", en: "Carbonate ion in solid CaCO₃" } },
      { symbol: "Ca²⁺", color: "#c2c7cc", label: { id: "Ion kalsium (silver doff, muatan 2+)", en: "Calcium ion (matte silver, 2+ charge)" } },
      { symbol: "[H₃O]⁺", color: "#e2e8f0", label: { id: "Ion hidronium (penyerang asam)", en: "Hydronium ion (acidic proton donor)" } },
      { symbol: "[HCO₃]⁻", color: "#475569", label: { id: "Ion bikarbonat (perantara, muatan −)", en: "Bicarbonate ion (intermediate, − charge)" } },
      { symbol: "H₂CO₃", color: "#64748b", label: { id: "Asam karbonat (perantara netral)", en: "Carbonic acid (neutral intermediate)" } },
      { symbol: "[NO₃]⁻ / [CH₃COO]⁻", color: "#3073f0", label: { id: "Anion penonton (berkurung + muatan −)", en: "Spectator anions (bracketed, − charge)" } },
      { symbol: "H₂O", color: "#e02426", label: { id: "Molekul air (penghidrasi Ca²⁺ & produk)", en: "Water molecule (Ca²⁺ hydration & product)" } },
      { symbol: "CO₂(g)", color: "#17171c", label: { id: "Gas karbon dioksida (molekul netral)", en: "Carbon dioxide gas (neutral molecule)" } },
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
            id: "Konsentrasi ion [H₃O]⁺ bebas di HNO₃ jauh lebih tinggi karena disosiasi sempurna.",
            en: "Free [H₃O]⁺ concentration is much higher in HNO₃ due to complete dissociation.",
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
        id: "Benar! Baik asam kuat maupun asam lemah bereaksi dengan CaCO₃, tetapi konsentrasi [H₃O]⁺ bebas yang tinggi pada asam kuat mempercepat pembentukan H₂CO₃ dan gas CO₂.",
        en: "Correct! Both strong and weak acids react with CaCO₃, but the higher free [H₃O]⁺ concentration in strong acids accelerates H₂CO₃ and CO₂ formation.",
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
      id: "Visualisasi spesies ion bermuatan ([H₃O]⁺, [NO₃]⁻, Na⁺, [OH]⁻) bergerak bebas di buret & labu serta perubahan warna indikator larutan.",
      en: "Charged ions ([H₃O]⁺, [NO₃]⁻, Na⁺, [OH]⁻) moving freely in the burette & flask with sigmoidal solution indicator color shift.",
    },
    durationSeconds: 42,
    glbPath: "/models/ar4_titration_btb.glb",
    usdzPath: "/models/ar4_titration_btb.usdz",
    cameraOrbit: "16deg 76deg 1.18m",
    cameraTarget: "0m 0.22m 0m",
    macro: {
      id: "Penambahan NaOH dari buret ke labu Erlenmeyer berisi HNO₃ + Bromtimol biru (BTB) mengubah warna larutan secara sigmoidal: Kuning murni (asam, pH < 6) → Hijau (titik ekuivalen, pH ≈ 7) → Biru (kelebihan basa, pH > 7,6).",
      en: "Adding NaOH from the burette into HNO₃ + Bromothymol Blue (BTB) shifts solution color sigmoidally: Pure Yellow (acidic, pH < 6) → Green (equivalence, pH ≈ 7) → Blue (excess base, pH > 7.6).",
    },
    submicro: {
      id: "Di buret terdapat ion Na⁺ (silver doff, +) dan [OH]⁻ (−) bergerak bebas (tidak ada molekul NaOH utuh). Di labu terdapat [H₃O]⁺ (putih berkurung +) dan [NO₃]⁻ (−) bergerak bebas. Saat [OH]⁻ bertemu [H₃O]⁺, atom O milik [OH]⁻ menempel pada H milik [H₃O]⁺ dan langsung membentuk 2 molekul H₂O netral. Indikator BTB ditampilkan melalui perubahan warna cairan.",
      en: "Inside the burette, Na⁺ (matte silver, +) and [OH]⁻ (−) move freely (no intact NaOH molecules). Inside the flask, [H₃O]⁺ (all-white H, bracketed +) and [NO₃]⁻ (−) move freely. When [OH]⁻ meets [H₃O]⁺, OH⁻'s oxygen contacts H₃O⁺'s hydrogen and immediately forms 2 neutral H₂O molecules. BTB is represented via solution color.",
    },
    symbolicEquations: [
      {
        id: "Persamaan molekuler: HNO₃(aq) + NaOH(aq) → NaNO₃(aq) + H₂O(l)",
        en: "Molecular equation: HNO₃(aq) + NaOH(aq) → NaNO₃(aq) + H₂O(l)",
      },
      {
        id: "Ionik bersih: [H₃O]⁺(aq) + [OH]⁻(aq) → 2 H₂O(l)",
        en: "Net ionic: [H₃O]⁺(aq) + [OH]⁻(aq) → 2 H₂O(l)",
      },
      {
        id: "Ion penonton: Na⁺(aq) dan [NO₃]⁻(aq) tetap bebas di larutan",
        en: "Spectator ions: Na⁺(aq) and [NO₃]⁻(aq) remain free in solution",
      },
    ],
    notes: [
      {
        id: "Semua ion di buret maupun labu bergerak bebas; model molekul BTB tidak digambar agar fokus pada reaksi netralisasi [H₃O]⁺ + [OH]⁻ → 2 H₂O dan perubahan warna larutan.",
        en: "All ions in both the burette and flask move freely; 3D BTB molecules are omitted so students focus on [H₃O]⁺ + [OH]⁻ → 2 H₂O and solution color change.",
      },
      {
        id: "Kurva titrasi asam kuat–basa kuat bersifat sigmoidal: larutan tetap kuning selama masih ada kelebihan [H₃O]⁺, berubah hijau tepat di titik ekuivalen (pH ≈ 7), lalu biru saat ada kelebihan [OH]⁻.",
        en: "Strong acid–strong base titration is sigmoidal: solution remains yellow while excess [H₃O]⁺ persists, turns green at equivalence (pH ≈ 7), and blue with excess [OH]⁻.",
      },
      {
        id: "Hitungan 'H₂O (baru)' hanya menghitung molekul air yang baru terbentuk dari reaksi netralisasi (pelarut air H₂O selalu melimpah sejak awal).",
        en: "The 'H₂O (new)' counter tracks only water molecules newly produced by neutralization (solvent H₂O is abundant throughout).",
      },
    ],
    stages: [
      {
        id: "ar4-s1",
        timeSeconds: 0,
        label: { id: "A. Asam — Kuning Murni", en: "A. Acidic — Pure Yellow" },
        description: {
          id: "Labu berisi 5 [H₃O]⁺ & 5 [NO₃]⁻ bergerak bebas; buret berisi 8 Na⁺ & 8 [OH]⁻ bergerak bebas. Larutan berwarna kuning (pH < 6).",
          en: "Flask holds 5 [H₃O]⁺ & 5 [NO₃]⁻ moving freely; burette holds 8 Na⁺ & 8 [OH]⁻ moving freely. Solution is yellow (pH < 6).",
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
          id: "Na⁺ dan [OH]⁻ menetes dari buret; atom O pada [OH]⁻ menempel H milik [H₃O]⁺ dan langsung membentuk 2 H₂O netral.",
          en: "Na⁺ and [OH]⁻ drip from the burette; OH⁻'s oxygen contacts H₃O⁺'s H and immediately forms 2 neutral H₂O molecules.",
        },
        cameraOrbit: "8deg 76deg 0.38m",
        cameraTarget: "0m 0.265m 0m",
        cameraLabel: { id: "Zoom Buret (Na⁺/[OH]⁻)", en: "Zoom Burette (Na⁺/[OH]⁻)" },
      },
      {
        id: "ar4-s3",
        timeSeconds: 22.5,
        label: { id: "C. Ekuivalen — Hijau", en: "C. Equivalence — Green" },
        description: {
          id: "Seluruh 5 [H₃O]⁺ tepat ternetralkan ([H₃O]⁺ = 0, [OH]⁻ = 0, H₂O baru = 10, Na⁺ = 5, [NO₃]⁻ = 5); larutan berwarna hijau (pH ≈ 7).",
          en: "All 5 [H₃O]⁺ are neutralized ([H₃O]⁺ = 0, [OH]⁻ = 0, new H₂O = 10, Na⁺ = 5, [NO₃]⁻ = 5); solution is green (pH ≈ 7).",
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
          id: "Tetes basa berlebih menghasilkan 2 [OH]⁻ bebas & 7 Na⁺ di labu; pH naik di atas 7,6 sehingga larutan berubah biru.",
          en: "Excess base drops leave 2 free [OH]⁻ & 7 Na⁺ in the flask; pH rises above 7.6 and the solution turns blue.",
        },
        cameraOrbit: "10deg 76deg 0.46m",
        cameraTarget: "0m 0.075m 0m",
        cameraLabel: { id: "Zoom Basa Berlebih", en: "Zoom Excess Base" },
      },
    ],
    atomLegend: [
      { symbol: "[H₃O]⁺", color: "#e2e8f0", label: { id: "Ion hidronium (berkurung + muatan +)", en: "Hydronium ion (bracketed, + charge)" } },
      { symbol: "[OH]⁻", color: "#e02426", label: { id: "Ion hidroksida (berkurung + muatan −)", en: "Hydroxide ion (bracketed, − charge)" } },
      { symbol: "H₂O", color: "#fb7185", label: { id: "Molekul air netral hasil netralisasi", en: "Neutral water molecule from neutralization" } },
      { symbol: "Na⁺", color: "#c2c7cc", label: { id: "Ion natrium (silver doff, muatan +)", en: "Sodium ion (matte silver, + charge)" } },
      { symbol: "[NO₃]⁻", color: "#3073f0", label: { id: "Ion nitrat (berkurung + muatan −)", en: "Nitrate ion (bracketed, − charge)" } },
    ],
    quickCheck: {
      question: {
        id: "Pada tahap D saat warna larutan berubah menjadi BIRU, spesies apa yang menjadi berlebih di dalam labu?",
        en: "In Stage D when the solution turns BLUE, which species is present in excess inside the flask?",
      },
      options: [
        {
          id: "a",
          text: {
            id: "Ion [OH]⁻ bebas dari NaOH sehingga pH larutan naik di atas 7,6 (basa).",
            en: "Free [OH]⁻ ions from NaOH, raising solution pH above 7.6 (basic).",
          },
        },
        {
          id: "b",
          text: {
            id: "Ion Na⁺ bereaksi langsung dengan [NO₃]⁻ membentuk endapan biru.",
            en: "Na⁺ ions react directly with [NO₃]⁻ to form a blue precipitate.",
          },
        },
      ],
      correctId: "a",
      explanation: {
        id: "Tepat! Kelebihan ion [OH]⁻ menaikkan pH di atas 7,6 sehingga indikator Bromtimol Biru berubah menjadi biru, sementara Na⁺ dan [NO₃]⁻ tetap menjadi ion penonton.",
        en: "Correct! Excess [OH]⁻ raises pH above 7.6 turning Bromothymol Blue to blue, while Na⁺ and [NO₃]⁻ remain spectator ions.",
      },
    },
  },
];

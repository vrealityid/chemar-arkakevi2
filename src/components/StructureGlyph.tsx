import type { ReactElement } from "react";

type Element = "H" | "O" | "N" | "C" | "Na" | "Ca" | "Hp";

interface Atom {
  el: Element;
  x: number;
  y: number;
}

interface Species {
  atoms: Atom[];
  bonds: [number, number][];
  double?: [number, number][];
  charge?: string;
  bracket?: boolean;
  label?: string;
}

// Ball-and-stick styling. Diameter ratios follow the client table (H = 3.0 cm basis):
// H 3.0 : O 6.4 : N 6.9 : C 7.4 : Ca 9.7 : Na 9.9 (momentary H+ 0.5, drawn with a visible floor).
const RADIUS_PER_CM = 1.4;
const SCALE = 20;

const ATOM_STYLE: Record<Element, { dia: number; fill: string; stroke: string; text?: string }> = {
  H: { dia: 3.0, fill: "#f4f6fa", stroke: "#8a94a3" },
  Hp: { dia: 1.4, fill: "#f4f6fa", stroke: "#8a94a3" },
  O: { dia: 6.4, fill: "#e02426", stroke: "#8f1214" },
  N: { dia: 6.9, fill: "#3073f0", stroke: "#1a439a" },
  C: { dia: 7.4, fill: "#17171c", stroke: "#000000" },
  Na: { dia: 9.9, fill: "#9457eb", stroke: "#5b2fa0", text: "#ffffff" },
  Ca: { dia: 9.7, fill: "#c2c7cc", stroke: "#7d848c", text: "#1e293b" },
};

const A = (el: Element, x: number, y: number): Atom => ({ el, x, y });

const SPECIES: Record<string, Species> = {
  H2O: {
    atoms: [A("O", 0, 0), A("H", -0.76, 0.59), A("H", 0.76, 0.59)],
    bonds: [[0, 1], [0, 2]],
  },
  H3O: {
    atoms: [A("O", 0, 0), A("H", 0, -1.0), A("H", -0.9, 0.5), A("H", 0.9, 0.5)],
    bonds: [[0, 1], [0, 2], [0, 3]],
    bracket: true,
    charge: "+",
  },
  OH: {
    atoms: [A("O", 0, 0), A("H", 0.68, 0.68)],
    bonds: [[0, 1]],
    bracket: true,
    charge: "−",
  },
  Hplus: {
    atoms: [A("Hp", 0, 0)],
    bonds: [],
    charge: "+",
  },
  HNO3: {
    atoms: [A("N", 0, 0), A("O", 0, -1.2), A("O", -1.05, 0.6), A("O", 1.05, 0.6), A("H", 1.72, 1.2)],
    bonds: [[0, 1], [0, 2], [0, 3], [3, 4]],
  },
  NO3: {
    atoms: [A("N", 0, 0), A("O", 0, -1.24), A("O", -1.07, 0.62), A("O", 1.07, 0.62)],
    bonds: [[0, 1], [0, 2], [0, 3]],
    bracket: true,
    charge: "−",
  },
  CH3COOH: {
    atoms: [
      A("C", -1.1, 0.3), A("C", 0.35, 0), A("O", 0.5, -1.2), A("O", 1.5, 0.8), A("H", 2.2, 0.45),
      A("H", -1.7, -0.6), A("H", -1.9, 0.95), A("H", -1.0, 1.4),
    ],
    bonds: [[0, 1], [1, 2], [1, 3], [3, 4], [0, 5], [0, 6], [0, 7]],
  },
  CH3COO: {
    atoms: [
      A("C", -1.1, 0.3), A("C", 0.35, 0), A("O", 0.5, -1.2), A("O", 1.5, 0.8),
      A("H", -1.7, -0.6), A("H", -1.9, 0.95), A("H", -1.0, 1.4),
    ],
    bonds: [[0, 1], [1, 2], [1, 3], [0, 4], [0, 5], [0, 6]],
    bracket: true,
    charge: "−",
  },
  CO3: {
    atoms: [A("C", 0, 0), A("O", 0, -1.28), A("O", -1.11, 0.64), A("O", 1.11, 0.64)],
    bonds: [[0, 1], [0, 2], [0, 3]],
    bracket: true,
    charge: "2−",
  },
  HCO3: {
    atoms: [A("C", 0, 0), A("O", 0, -1.25), A("O", -1.1, 0.62), A("O", 1.1, 0.62), A("H", 1.78, 1.25)],
    bonds: [[0, 1], [0, 2], [0, 3], [3, 4]],
    bracket: true,
    charge: "−",
  },
  H2CO3: {
    atoms: [
      A("C", 0, 0), A("O", 0, -1.25), A("O", -1.1, 0.62), A("O", 1.1, 0.62),
      A("H", -1.78, 1.25), A("H", 1.78, 1.25),
    ],
    bonds: [[0, 1], [0, 2], [0, 3], [2, 4], [3, 5]],
  },
  CO2: {
    atoms: [A("O", -1.16, 0), A("C", 0, 0), A("O", 1.16, 0)],
    bonds: [[0, 1], [1, 2]],
  },
  Na: {
    atoms: [A("Na", 0, 0)],
    bonds: [],
    charge: "+",
    label: "Na",
  },
  Ca: {
    atoms: [A("Ca", 0, 0)],
    bonds: [],
    charge: "2+",
    label: "Ca",
  },
};

const SYMBOL_TO_KEYS: Record<string, string[]> = {
  "HNO₃": ["HNO3"],
  "CH₃COOH": ["CH3COOH"],
  "H₂O": ["H2O"],
  "H⁺": ["Hplus"],
  "[H₃O]⁺": ["H3O"],
  "[OH]⁻": ["OH"],
  "[NO₃]⁻": ["NO3"],
  "[CH₃COO]⁻": ["CH3COO"],
  "[NO₃]⁻ / [CH₃COO]⁻": ["NO3", "CH3COO"],
  "[CO₃]²⁻": ["CO3"],
  "[HCO₃]⁻": ["HCO3"],
  "H₂CO₃": ["H2CO3"],
  "CO₂(g)": ["CO2"],
  "Na⁺": ["Na"],
  "Ca²⁺": ["Ca"],
};

export function hasStructureGlyph(symbol: string): boolean {
  return Boolean(SYMBOL_TO_KEYS[symbol]);
}

function radius(el: Element): number {
  return ATOM_STYLE[el].dia * RADIUS_PER_CM;
}

function Glyph({ species, title }: { species: Species; title: string }): ReactElement {
  const pts = species.atoms.map((a) => ({ ...a, px: a.x * SCALE, py: a.y * SCALE, r: radius(a.el) }));
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const p of pts) {
    minX = Math.min(minX, p.px - p.r);
    maxX = Math.max(maxX, p.px + p.r);
    minY = Math.min(minY, p.py - p.r);
    maxY = Math.max(maxY, p.py + p.r);
  }

  const bracketPad = species.bracket ? 12 : 4;
  const badgeRoom = species.charge ? 10 : 0;
  const left = minX - bracketPad;
  const right = maxX + bracketPad;
  const top = minY - 6 - badgeRoom * (species.bracket ? 1 : 0.6);
  const bottom = maxY + 6;
  const rightWithBadge = species.charge ? right + 12 : right;
  const width = rightWithBadge - left;
  const height = bottom - top;
  const bTop = minY - 5;
  const bBottom = maxY + 5;
  const serif = 5;

  return (
    <svg
      viewBox={`${left} ${top} ${width} ${height}`}
      width={Math.round(width * 0.98)}
      height={Math.round(height * 0.98)}
      className="max-w-[9rem]"
      role="img"
      aria-label={title}
      focusable="false"
    >
      <title>{title}</title>
      {species.bonds.map(([i, j], idx) => (
        <line
          key={`b-${idx}`}
          x1={pts[i].px}
          y1={pts[i].py}
          x2={pts[j].px}
          y2={pts[j].py}
          stroke="#8f98a6"
          strokeWidth={4}
          strokeLinecap="round"
        />
      ))}
      {pts.map((p, idx) => {
        const st = ATOM_STYLE[p.el];
        return (
          <g key={`a-${idx}`}>
            <circle cx={p.px} cy={p.py} r={p.r} fill={st.fill} stroke={st.stroke} strokeWidth={1} />
            {species.label && st.text ? (
              <text
                x={p.px}
                y={p.py + 4}
                textAnchor="middle"
                fontSize={12}
                fontWeight={700}
                fill={st.text}
                fontFamily="ui-sans-serif, system-ui, sans-serif"
              >
                {species.label}
              </text>
            ) : null}
          </g>
        );
      })}
      {species.bracket ? (
        <g fill="none" stroke="#243042" strokeWidth={2.2} strokeLinecap="square">
          <path d={`M ${left + serif} ${bTop} H ${left} V ${bBottom} H ${left + serif}`} />
          <path d={`M ${right - serif} ${bTop} H ${right} V ${bBottom} H ${right - serif}`} />
        </g>
      ) : null}
      {species.charge ? (
        <g>
          <circle
            cx={right + 2}
            cy={top + 8}
            r={species.charge.length > 1 ? 8.6 : 7.4}
            fill="#1f2933"
          />
          <text
            x={right + 2}
            y={top + 12}
            textAnchor="middle"
            fontSize={species.charge.length > 1 ? 9.5 : 12}
            fontWeight={700}
            fill="#ffffff"
            fontFamily="ui-sans-serif, system-ui, sans-serif"
          >
            {species.charge}
          </text>
        </g>
      ) : null}
    </svg>
  );
}

export function StructureGlyph({ symbol }: { symbol: string }): ReactElement | null {
  const keys = SYMBOL_TO_KEYS[symbol];
  if (!keys) return null;
  return (
    <span className="flex shrink-0 items-center justify-center gap-1.5">
      {keys.map((key) => (
        <Glyph key={key} species={SPECIES[key]} title={symbol} />
      ))}
    </span>
  );
}

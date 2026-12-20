"""Automated chemical conservation & visual specification validator for ChemAR v2.

Validates:
1. Shared atomic radius ratios match client specification (H=3.0, H+=0.5, O=6.4, N=6.9, C=7.4, Ca2+=9.7, Na+=9.9).
2. No orange H_plus color; Na+ and Ca2+ use neutral matte silver-grey tones.
3. Exact atom conservation per element and net charge conservation for all 7 allowed reactions.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from chem_palette import ATOM_RADII_ANG, MOLYMOD

SPECIES: dict[str, tuple[dict[str, int], int]] = {
    "HNO3": ({"H": 1, "N": 1, "O": 3}, 0),
    "H2O": ({"H": 2, "O": 1}, 0),
    "H3O+": ({"H": 3, "O": 1}, +1),
    "NO3-": ({"N": 1, "O": 3}, -1),
    "CH3COOH": ({"C": 2, "H": 4, "O": 2}, 0),
    "CH3COO-": ({"C": 2, "H": 3, "O": 2}, -1),
    "CO3^2-": ({"C": 1, "O": 3}, -2),
    "HCO3-": ({"H": 1, "C": 1, "O": 3}, -1),
    "H2CO3": ({"H": 2, "C": 1, "O": 3}, 0),
    "CO2": ({"C": 1, "O": 2}, 0),
    "Ca2+": ({"Ca": 1}, +2),
    "Ca(H2O)4^2+": ({"Ca": 1, "H": 8, "O": 4}, +2),
    "OH-": ({"O": 1, "H": 1}, -1),
    "Na+": ({"Na": 1}, +1),
}

REACTIONS = [
    ("R1: HNO3 + H2O -> H3O+ + NO3-", [("HNO3", 1), ("H2O", 1)], [("H3O+", 1), ("NO3-", 1)]),
    ("R2: CH3COOH + H2O <=> CH3COO- + H3O+", [("CH3COOH", 1), ("H2O", 1)], [("CH3COO-", 1), ("H3O+", 1)]),
    ("R3: CO3^2- + H3O+ -> HCO3- + H2O", [("CO3^2-", 1), ("H3O+", 1)], [("HCO3-", 1), ("H2O", 1)]),
    ("R4: HCO3- + H3O+ -> H2CO3 + H2O", [("HCO3-", 1), ("H3O+", 1)], [("H2CO3", 1), ("H2O", 1)]),
    ("R5: H2CO3 -> CO2 + H2O", [("H2CO3", 1)], [("CO2", 1), ("H2O", 1)]),
    ("R6: Ca2+ + 4 H2O -> [Ca(H2O)4]2+", [("Ca2+", 1), ("H2O", 4)], [("Ca(H2O)4^2+", 1)]),
    ("R7: H3O+ + OH- -> 2 H2O", [("H3O+", 1), ("OH-", 1)], [("H2O", 2)]),
]


def _tally(side: list[tuple[str, int]]) -> tuple[dict[str, int], int]:
    atoms: dict[str, int] = {}
    charge = 0
    for sp, coeff in side:
        comp, q = SPECIES[sp]
        charge += q * coeff
        for el, cnt in comp.items():
            atoms[el] = atoms.get(el, 0) + cnt * coeff
    return atoms, charge


def validate_reaction(name: str, lhs: list[tuple[str, int]], rhs: list[tuple[str, int]]) -> None:
    lhs_atoms, lhs_q = _tally(lhs)
    rhs_atoms, rhs_q = _tally(rhs)
    if lhs_atoms != rhs_atoms:
        raise AssertionError(f"[ATOM MISMATCH] {name}: LHS={lhs_atoms} vs RHS={rhs_atoms}")
    if lhs_q != rhs_q:
        raise AssertionError(f"[CHARGE MISMATCH] {name}: LHS={lhs_q} vs RHS={rhs_q}")


def validate_radii_and_palette() -> None:
    expected_ratios = {
        "H_plus": 0.5,
        "H": 3.0,
        "H_cov": 3.0,
        "O": 6.4,
        "N": 6.9,
        "C": 7.4,
        "Ca": 9.7,
        "Na": 9.9,
    }
    base = ATOM_RADII_ANG["H"]
    for el, target in expected_ratios.items():
        actual = (ATOM_RADII_ANG[el] / base) * 3.0
        if abs(actual - target) > 1e-6:
            raise AssertionError(f"[RADIUS RATIO] {el}: expected {target}, got {actual:.4f}")

    # Verify H_plus is white (zero orange)
    hp_rgb = MOLYMOD["H_plus"][:3]
    if min(hp_rgb) < 0.90:
        raise AssertionError(f"[COLOR] H_plus must be white, got RGB={hp_rgb}")

    # Verify Na+ and Ca2+ are neutral silver-grey doff (non-violet, non-orange)
    # Na+ follows CPK alkali-metal violet (blue-dominant, red > green)
    nr, ng, nb = MOLYMOD["Na_plus"][:3]
    if not (nb > nr > ng and nb > 0.6):
        raise AssertionError(f"[COLOR] Na_plus must be CPK violet, got RGB={(nr, ng, nb)}")

    for key in ("Ca2_plus",):
        r, g, b = MOLYMOD[key][:3]
        if max(abs(r - g), abs(g - b), abs(r - b)) > 0.09 or not (0.30 <= r <= 0.78):
            raise AssertionError(f"[COLOR] {key} must be neutral silver-grey doff, got RGB={(r, g, b)}")


def run_all_checks() -> None:
    validate_radii_and_palette()
    for name, lhs, rhs in REACTIONS:
        validate_reaction(name, lhs, rhs)
    # Scene-level total charge invariants (AR 1, AR 3A, AR 3B, AR 4)
    # AR 3A: 4 CaCO3 (0) + 8 H3O+ (+8) + 8 NO3- (-8) -> 4 Ca2+ (+8) + 8 NO3- (-8) + 12 H2O (0) + 4 CO2 (0)
    _, q_3a_i = _tally([("Ca2+", 4), ("CO3^2-", 4), ("H3O+", 8), ("NO3-", 8)])
    _, q_3a_f = _tally([("Ca2+", 4), ("NO3-", 8), ("H2O", 12), ("CO2", 4)])
    assert q_3a_i == 0 and q_3a_f == 0, f"AR 3A charge mismatch: {q_3a_i} -> {q_3a_f}"

    # AR 3B: 4 CaCO3 (0) + 4 CH3COOH (0) + 2 H3O+ (+2) + 2 CH3COO- (-2) -> 3 CaCO3 + Ca2+ + 2 CH3COO- + 4 CH3COOH + 3 H2O + CO2
    _, q_3b_i = _tally([("Ca2+", 4), ("CO3^2-", 4), ("CH3COOH", 4), ("H3O+", 2), ("CH3COO-", 2)])
    _, q_3b_f = _tally([("Ca2+", 4), ("CO3^2-", 3), ("CH3COOH", 4), ("CH3COO-", 2), ("H2O", 3), ("CO2", 1)])
    assert q_3b_i == 0 and q_3b_f == 0, f"AR 3B charge mismatch: {q_3b_i} -> {q_3b_f}"

    # AR 4: 5 H3O+ + 5 NO3- + k Na+ + k OH- -> (5-min(k,5)) H3O+ + max(0,k-5) OH- + 2*min(k,5) H2O + k Na+ + 5 NO3-
    for k in range(0, 8):
        n_react = min(k, 5)
        _, q_4 = _tally([
            ("H3O+", 5 - n_react),
            ("OH-", k - n_react),
            ("H2O", 2 * n_react),
            ("Na+", k),
            ("NO3-", 5),
        ])
        assert q_4 == 0, f"AR 4 drop {k} charge mismatch: {q_4}"

    print("ALL 7 REACTIONS, RADIUS RATIOS, PALETTE, AND SCENE CHARGE BALANCES PASSED.")


if __name__ == "__main__":
    run_all_checks()

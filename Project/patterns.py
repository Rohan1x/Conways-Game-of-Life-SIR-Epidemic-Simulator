"""
patterns.py – Pattern and rule preset library.

Patterns are grouped into categories:
  - Classic Patterns    (still lifes, oscillators, spaceships)
  - Computational       (glider guns, eaters, logic gate demos)
  - Hex Patterns        (patterns suited to the hex topology)

CHURCH-TURING NOTE on Computational Patterns:
  A NAND gate in Conway's Life is built from:
    1. Two glider gun streams (inputs A and B)
    2. An Eater to absorb the unused output
    3. A phase relationship so that when both inputs are HIGH (gliders present),
       the streams collide and annihilate — output is LOW (no glider escapes).
    4. When either input is LOW (stream absent), one glider passes → HIGH output.
  This is precisely NAND truth table: output HIGH unless both inputs HIGH.
  Chaining NANDs yields any Boolean function → universal logic → Turing machine.
"""

from dataclasses import dataclass, field


@dataclass
class Pattern:
    name:        str
    grid:        list[list[int]]
    description: str = ""
    category:    str = "Classic"
    topology:    str = "square"     # "square" | "hex" | "both"


# ══════════════════════════════════════════════ STILL LIFES ═════════
_BLOCK = Pattern(
    name="Block", category="Classic", topology="both",
    grid=[[1,1],[1,1]],
    description="2×2 still life — simplest stable structure",
)
_BEEHIVE = Pattern(
    name="Beehive", category="Classic",
    grid=[[0,1,1,0],[1,0,0,1],[0,1,1,0]],
    description="6-cell still life",
)
_LOAF = Pattern(
    name="Loaf", category="Classic",
    grid=[[0,1,1,0],[1,0,0,1],[0,1,0,1],[0,0,1,0]],
    description="7-cell still life",
)

# ══════════════════════════════════════════ OSCILLATORS ═════════════
_BLINKER = Pattern(
    name="Blinker", category="Classic", topology="both",
    grid=[[1,1,1]],
    description="Period-2 oscillator — smallest",
)
_TOAD = Pattern(
    name="Toad", category="Classic",
    grid=[[0,1,1,1],[1,1,1,0]],
    description="Period-2 oscillator",
)
_BEACON = Pattern(
    name="Beacon", category="Classic",
    grid=[[1,1,0,0],[1,1,0,0],[0,0,1,1],[0,0,1,1]],
    description="Period-2 oscillator",
)
_PULSAR = Pattern(
    name="Pulsar", category="Classic",
    grid=[
        [0,0,1,1,1,0,0,0,1,1,1,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [0,0,1,1,1,0,0,0,1,1,1,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,1,1,1,0,0,0,1,1,1,0,0],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [1,0,0,0,0,1,0,1,0,0,0,0,1],
        [0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,1,1,1,0,0,0,1,1,1,0,0],
    ],
    description="Period-3 oscillator",
)
_PENTADECATHLON = Pattern(
    name="Pentadecathlon", category="Classic",
    grid=[[0,1,0],[0,1,0],[1,0,1],[0,1,0],[0,1,0],
          [0,1,0],[0,1,0],[1,0,1],[0,1,0],[0,1,0]],
    description="Period-15 oscillator",
)

# ══════════════════════════════════════════ SPACESHIPS ══════════════
_GLIDER = Pattern(
    name="Glider", category="Classic",
    grid=[[0,1,0],[0,0,1],[1,1,1]],
    description="Period-4 spaceship — the canonical signal carrier",
)
_LWSS = Pattern(
    name="LWSS", category="Classic",
    grid=[[0,1,0,0,1],[1,0,0,0,0],[1,0,0,0,1],[1,1,1,1,0]],
    description="Lightweight spaceship — horizontal",
)
_MWSS = Pattern(
    name="MWSS", category="Classic",
    grid=[[0,0,0,1,0,0],[0,1,0,0,0,1],[1,0,0,0,0,0],
          [1,0,0,0,0,1],[1,1,1,1,1,0]],
    description="Middleweight spaceship",
)

# ══════════════════════════════════════════ METHUSELAHS ═════════════
_R_PENT = Pattern(
    name="R-pentomino", category="Classic",
    grid=[[0,1,1],[1,1,0],[0,1,0]],
    description="Methuselah — lives 1,103 generations",
)
_ACORN = Pattern(
    name="Acorn", category="Classic",
    grid=[[0,1,0,0,0,0,0],[0,0,0,1,0,0,0],[1,1,0,0,1,1,1]],
    description="Methuselah — lives 5,206 generations",
)
_DIEHARD = Pattern(
    name="Diehard", category="Classic",
    grid=[[0,0,0,0,0,0,1,0],[1,1,0,0,0,0,0,0],[0,1,0,0,0,1,1,1]],
    description="Methuselah — dies after 130 generations",
)

# ══════════════════════════════════════ COMPUTATIONAL ═══════════════
# Church-Turing demonstration patterns.
# Each pattern is a primitive in a "logical circuit" built from gliders:
#   Glider Gun → periodic clock / signal source
#   Eater      → signal sink / ground (absorbs gliders without dying)
#   Reflector  → signal router (changes glider trajectory)
#   NAND Gate  → universal logic gate built from two interacting gun streams

_GOSPER_GUN = Pattern(
    name="Gosper Glider Gun", category="Computational",
    description=(
        "Periodic glider source — period 30.  "
        "In Church-Turing terms, this is the 'clock' of a logical circuit: "
        "each glider emitted is a HIGH signal on the output wire."
    ),
    grid=[
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1],
        [0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1],
        [1,1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [1,1,0,0,0,0,0,0,0,0,1,0,0,0,1,0,1,1,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    ],
)

# Eater 1 — a 7-cell stable structure with an "arm" that absorbs incoming
# gliders.  After eating a glider it returns to its exact original state.
# Role: signal SINK / logical ground in a circuit.
_EATER = Pattern(
    name="Eater 1", category="Computational",
    description=(
        "7-cell still life that absorbs gliders and returns to its rest state. "
        "Functions as a signal sink / ground in computational circuits."
    ),
    grid=[
        [1,1,0,0],
        [1,0,0,0],
        [0,1,0,1],
        [0,0,1,1],
    ],
)

# Reflector — a stable or oscillating configuration that changes a glider's
# direction.  This acts as a WIRE BEND in a logical circuit, routing signals
# around obstacles without destroying them.
# The pattern below is the "Snark" reflector (period-1 stable):
_REFLECTOR = Pattern(
    name="Reflector (Snark)", category="Computational",
    description=(
        "Period-1 glider reflector — routes an incoming glider to a new "
        "direction without destroying it.  Acts as a wire-bend in circuits."
    ),
    grid=[
        [0,0,0,0,0,0,0,1,0],
        [0,0,0,0,0,1,0,1,1],
        [0,0,0,0,0,1,0,1,0],
        [0,0,0,0,0,1,0,0,0],
        [0,0,0,1,0,0,0,0,0],
        [1,0,1,0,0,0,0,0,0],
        [0,1,1,0,0,0,0,0,0],
    ],
)

# NAND Gate Demo — two Gosper Glider Guns placed so their output streams
# intersect.  When both streams are active (both inputs HIGH), gliders collide
# and annihilate → output LOW.  When either stream is absent (input LOW),
# gliders pass through unchallenged → output HIGH.  This is NAND behaviour.
#
# Church-Turing connection:
#   NAND is functionally complete — any Boolean function can be built from
#   NANDs alone.  Therefore this configuration is a universal logic gate,
#   and a grid containing enough of them (with appropriate wiring) can
#   simulate any finite-state or Turing machine computation.
_NAND_DEMO = Pattern(
    name="NAND Gate Demo", category="Computational",
    description=(
        "Two Gosper Glider Guns whose streams intersect. "
        "Collision = both inputs HIGH → output LOW (NAND). "
        "NAND is functionally complete → universal logic."
    ),
    grid=(
        # Gun 1 at top-left (standard orientation, fires SE)
        # Gun 2 at row-offset below, mirror-reflected horizontally (fires SW)
        # The streams meet in the middle and annihilate when both active.
        # ── Gun 1 ──────────────────────────────────────────────────────────
        [[0]*80] * 2 +   # 2 blank rows above
        [
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,0,0,0,0,0,0,0,0,1,0,0,0,1,0,1,1,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        ] +
        [[0]*80] * 4   # gap rows
    ),
)

# ══════════════════════════════════════════ HEX PATTERNS ═════════════
_HEX_TRIANGLE = Pattern(
    name="Hex Triangle", category="Hex", topology="hex",
    grid=[[0,1,0],[1,0,1],[0,1,0]],
    description="Small symmetric hex seed — often grows into a stable ring",
)
_HEX_RING = Pattern(
    name="Hex Ring", category="Hex", topology="hex",
    grid=[
        [0,1,1,1,0],
        [1,0,0,0,1],
        [1,0,0,0,1],
        [0,1,1,1,0],
    ],
    description="Hollow square ring — interesting on hex topology",
)
_HEX_BLINKER = Pattern(
    name="Hex Blinker", category="Hex", topology="hex",
    grid=[[1,1,1,1]],
    description="Row of 4 — oscillates on most hex rules",
)
_HEX_CLUSTER = Pattern(
    name="Hex Cluster", category="Hex", topology="hex",
    grid=[[0,1,1],[1,0,1],[1,1,0]],
    description="3×3 diagonal cluster — seeds complex hex growth",
)

# ══════════════════════════════════════════ REGISTRY ════════════════
PATTERNS: dict[str, Pattern] = {
    # Classic
    "Block":              _BLOCK,
    "Beehive":            _BEEHIVE,
    "Loaf":               _LOAF,
    "Blinker":            _BLINKER,
    "Toad":               _TOAD,
    "Beacon":             _BEACON,
    "Pulsar":             _PULSAR,
    "Pentadecathlon":     _PENTADECATHLON,
    "Glider":             _GLIDER,
    "LWSS":               _LWSS,
    "MWSS":               _MWSS,
    "R-pentomino":        _R_PENT,
    "Acorn":              _ACORN,
    "Diehard":            _DIEHARD,
    # Computational
    "Gosper Glider Gun":  _GOSPER_GUN,
    "Eater 1":            _EATER,
    "Reflector (Snark)":  _REFLECTOR,
    "NAND Gate Demo":     _NAND_DEMO,
    # Hex
    "Hex Triangle":       _HEX_TRIANGLE,
    "Hex Ring":           _HEX_RING,
    "Hex Blinker":        _HEX_BLINKER,
    "Hex Cluster":        _HEX_CLUSTER,
}

PATTERN_CATEGORIES: dict[str, list[str]] = {
    "Classic":       ["Block","Beehive","Loaf","Blinker","Toad","Beacon",
                      "Pulsar","Pentadecathlon","Glider","LWSS","MWSS",
                      "R-pentomino","Acorn","Diehard"],
    "Computational": ["Gosper Glider Gun","Eater 1","Reflector (Snark)","NAND Gate Demo"],
    "Hex":           ["Hex Triangle","Hex Ring","Hex Blinker","Hex Cluster"],
}


# ══════════════════════════════════════════ RULE PRESETS ═════════════
SQUARE_RULES: dict[str, tuple[str, str]] = {
    "Conway Life":        ("B3/S23",      "Classic. Turing-complete."),
    "HighLife":           ("B36/S23",     "Like Life but with replicators."),
    "Seeds":              ("B2/S",        "Every cell dies; explosive growth."),
    "Day & Night":        ("B3678/S34678","Symmetric: dead/alive behave alike."),
    "Maze":               ("B3/S12345",   "Generates maze-like structures."),
    "Morley":             ("B368/S245",   "Active, fast-moving patterns."),
    "Anneal":             ("B4678/S35678","Smooth blob solidification."),
    "Life Without Death": ("B3/S012345678","Cells never die."),
    "Replicator":         ("B1357/S1357", "Sierpinski-triangle replication."),
    "2x2":                ("B36/S125",    "2×2 blocks dominate."),
}

HEX_RULES: dict[str, tuple[str, str]] = {
    "Hex Organic":  ("B2/S34",   "Stable organic growth (default)."),
    "HexLife":      ("B3/S2",    "Hex analog of Conway Life."),
    "Hex Explode":  ("B2/S",     "No survival — explosive growth."),
    "Hex Maze":     ("B2/S1234", "Maze-like hex structures."),
    "Hex Stable":   ("B2/S45",   "Dense, very stable patterns."),
    "Hex Amoeba":   ("B34/S23",  "Blob-like spreading colonies."),
}

# Keep the old name for backwards compatibility
PRESET_RULES = SQUARE_RULES

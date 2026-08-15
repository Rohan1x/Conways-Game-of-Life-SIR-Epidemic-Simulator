"""
grid.py – Cellular automaton grid engine (square and hexagonal topologies).

THEORETICAL CONTEXT (CSE 355):

  CHURCH-TURING THESIS & THIS SIMULATION
  ───────────────────────────────────────
  Both the square (8-neighbor) and hexagonal (6-neighbor) grids implemented
  here are instances of a synchronous parallel automaton — a special case of
  a finite-state transducer operating over a 2-D tape.

  Conway's Life (B3/S23 on the square grid) is Turing-complete:
    - Gliders serve as data-carrying signals (analogous to tape head movement).
    - Still lifes (blocks, beehives) act as wires and memory elements.
    - Glider collisions implement logical operations (AND, NOT, OR, NAND).
    - A Gosper Glider Gun provides a periodic clock signal.
  By composing these primitives, any Turing machine transition function
  can be encoded as an initial cell configuration (demonstrated in Golly).

  The Church-Turing Thesis therefore applies: if a function is computable,
  a suitable Game of Life starting state will compute it.  This grid is not
  just a visual curiosity — it is, in principle, a universal computer.

  PER-CELL MODEL (Finite-State Machine)
  ──────────────────────────────────────
    States  Q = {0=dead, 1=alive}
    Input   Σ = {0, 1, …, max_neighbors}   (neighbor count)
    δ : Q × Σ → Q   (local transition function, encoded by Bx/Sy rule)

  GLOBAL MODEL (Synchronous Parallel Automaton)
  ──────────────────────────────────────────────
    All |Q|^(n×m) cells evaluate δ simultaneously using the SAME generation's
    neighbour states.  Double buffering enforces this: next_cells is a fresh
    numpy array computed entirely from self.cells before any swap occurs.
"""

import numpy as np
from abc import ABC, abstractmethod
from scipy.ndimage import convolve

# Moore kernel for square-grid neighbour counting
_MOORE_KERNEL = np.array([[1, 1, 1],
                           [1, 0, 1],
                           [1, 1, 1]], dtype=np.uint8)


# ══════════════════════════════════════════════════════ Base ════════
class BaseGrid(ABC):
    """
    Abstract base for any cellular automaton grid topology.

    Subclasses provide count_neighbors(), topology_name, and max_neighbors.
    All other logic (step, rule parsing, editing, save/load) lives here.
    """

    def __init__(self, cols: int, rows: int, rule: str):
        self.cols = cols
        self.rows = rows
        self.cells:      np.ndarray = np.zeros((rows, cols), dtype=np.uint8)
        self.generation: int = 0
        self.toroidal:   bool = True

        # Highlight masks — set each step, consumed by renderer
        self.born_mask:  np.ndarray = np.zeros((rows, cols), dtype=bool)
        self.dying_mask: np.ndarray = np.zeros((rows, cols), dtype=bool)

        # Age grid: how many consecutive generations a cell has been alive.
        # Resets to 0 on death.  Used by the heatmap renderer.
        self.age_grid:   np.ndarray = np.zeros((rows, cols), dtype=np.int32)

        self.rule_string:    str       = ""
        self.birth_set:      frozenset = frozenset()
        self.survival_set:   frozenset = frozenset()
        self.parse_rule(rule)

    # ── abstract interface ────────────────────────────────────────────
    @property
    @abstractmethod
    def topology_name(self) -> str:
        """Human-readable topology label for the UI stats panel."""

    @property
    @abstractmethod
    def max_neighbors(self) -> int:
        """Upper bound on neighbour count (8 for square, 6 for hex)."""

    @abstractmethod
    def count_neighbors(self) -> np.ndarray:
        """Return int32 array (rows×cols) of neighbour sums for all cells."""

    # ── rule parsing ──────────────────────────────────────────────────
    def parse_rule(self, rule_str: str) -> bool:
        """
        Parse a Bx/Sy rule string into birth_set and survival_set.

        The rule encodes the local transition function δ as two integer sets.
        Validation rejects neighbour counts exceeding max_neighbors so that
        hex rules (max 6) are not accepted on square grids and vice-versa.
        """
        rule_str = rule_str.strip().upper()
        try:
            b_part, s_part = rule_str.split("/")
            if not b_part.startswith("B") or not s_part.startswith("S"):
                return False
            birth    = frozenset(int(c) for c in b_part[1:])
            survival = frozenset(int(c) for c in s_part[1:])
            if not all(0 <= n <= self.max_neighbors for n in birth | survival):
                return False
            self.rule_string  = rule_str
            self.birth_set    = birth
            self.survival_set = survival
            return True
        except (ValueError, AttributeError):
            return False

    # ── simulation ────────────────────────────────────────────────────
    def step(self) -> None:
        """
        Advance one generation — synchronous parallel update (double-buffered).

        Reads: self.cells (generation t)
        Writes: next_cells (generation t+1), then swaps.
        No cell observes its own or a neighbour's t+1 state during computation,
        which is the invariant that makes glider timing deterministic and
        reproducible — a prerequisite for Turing-complete signal processing.
        """
        neighbors = self.count_neighbors()          # read t
        alive = self.cells.astype(bool)
        dead  = ~alive

        next_cells = np.zeros((self.rows, self.cols), dtype=np.uint8)
        for b in self.birth_set:
            next_cells |= (dead  & (neighbors == b)).view(np.uint8)
        for s in self.survival_set:
            next_cells |= (alive & (neighbors == s)).view(np.uint8)

        # Highlight masks (visual only; do not affect automaton logic)
        self.born_mask  = (next_cells == 1) & (self.cells == 0)
        self.dying_mask = (next_cells == 0) & (self.cells == 1)

        # Cell age: increments while alive, resets to 0 on death
        self.age_grid = np.where(
            next_cells == 1, self.age_grid + 1, 0
        ).astype(np.int32)

        self.cells = next_cells             # swap buffers
        self.generation += 1

    # ── editing ───────────────────────────────────────────────────────
    def toggle_cell(self, col: int, row: int) -> None:
        if 0 <= col < self.cols and 0 <= row < self.rows:
            self.cells[row, col] ^= 1

    def set_cell(self, col: int, row: int, value: int = 1) -> None:
        if 0 <= col < self.cols and 0 <= row < self.rows:
            self.cells[row, col] = value

    def clear(self) -> None:
        self.cells[:]      = 0
        self.born_mask[:]  = False
        self.dying_mask[:] = False
        self.age_grid[:]   = 0
        self.generation    = 0

    def randomize(self, density: float = 0.30) -> None:
        self.cells = np.random.choice(
            [0, 1], size=(self.rows, self.cols),
            p=[1.0 - density, density]
        ).astype(np.uint8)
        self.born_mask[:]  = False
        self.dying_mask[:] = False
        self.age_grid[:]   = 0
        self.generation    = 0

    def place_pattern(self, pattern: list[list[int]], col: int, row: int) -> None:
        for dr, pat_row in enumerate(pattern):
            for dc, val in enumerate(pat_row):
                r, c = row + dr, col + dc
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    self.cells[r, c] = val

    # ── save / load ───────────────────────────────────────────────────
    def get_state(self) -> np.ndarray:
        return self.cells.copy()

    def set_state(self, state: np.ndarray) -> None:
        if state.shape == (self.rows, self.cols):
            self.cells        = state.astype(np.uint8)
            self.born_mask[:] = False
            self.dying_mask[:]= False
            self.age_grid[:]  = 0

    # ── properties ────────────────────────────────────────────────────
    @property
    def alive_count(self) -> int:
        return int(self.cells.sum())


# ══════════════════════════════════════════ SquareGrid ══════════════
class SquareGrid(BaseGrid):
    """
    Standard 2-D rectangular grid with Moore neighbourhood (8 neighbours).

    Uses scipy's convolve() for O(n·m) vectorised neighbour counting.
    Default rule: B3/S23 (Conway's Life).
    """

    DEFAULT_RULE = "B3/S23"

    @property
    def topology_name(self) -> str:
        return "Square (8-neighbor)"

    @property
    def max_neighbors(self) -> int:
        return 8

    def count_neighbors(self) -> np.ndarray:
        mode = "wrap" if self.toroidal else "constant"
        return convolve(self.cells, _MOORE_KERNEL, mode=mode, cval=0).astype(np.int32)


# ══════════════════════════════════════════ HexGrid ═════════════════
class HexGrid(BaseGrid):
    """
    Hexagonal grid using odd-r offset coordinates (pointy-top hexagons).

    COORDINATE SYSTEM
    ─────────────────
    Cells are stored in a standard (row, col) numpy array, but conceptually
    laid out as a hex tiling where every odd row is shifted right by half a
    cell width.  This is the "odd-r offset" scheme from redblobgames.com.

    NEIGHBOURHOOD (6 neighbours per cell)
    ──────────────────────────────────────
    The column offsets for the top and bottom neighbours depend on row parity:

         Even row (row % 2 == 0):          Odd row (row % 2 == 1):
           (dc, dr) pairs:                   (dc, dr) pairs:
           (-1,-1)  (0,-1)                    (0,-1)  (1,-1)
            (-1, 0)   (1, 0)                   (-1, 0)  (1, 0)
           (-1,+1)  (0,+1)                    (0,+1)  (1,+1)

    THEORETICAL NOTE
    ────────────────
    The 6-neighbor topology reduces the neighbour input alphabet to {0,…,6},
    yielding a smaller but still rich transition function space.  Certain hex
    rules (e.g. B2/S34) produce stable, organic growth analogous to Conway
    Life's stable patterns, demonstrating that Turing-rich behaviour is not
    exclusive to the 8-neighbor Moore neighbourhood.

    Default rule: B2/S34 ("Organic" — stable, natural-looking growth).
    """

    DEFAULT_RULE = "B2/S34"

    @property
    def topology_name(self) -> str:
        return "Hexagonal (6-neighbor)"

    @property
    def max_neighbors(self) -> int:
        return 6

    def count_neighbors(self) -> np.ndarray:
        """
        Vectorised 6-neighbour counting for odd-r offset coordinates.

        Each row is processed in one numpy operation across all columns.
        Total cost: 6 × rows iterations, each touching the full column vector.
        """
        rows, cols = self.rows, self.cols
        neighbors  = np.zeros((rows, cols), dtype=np.int32)
        col_idx    = np.arange(cols)

        for row in range(rows):
            p = row % 2          # parity: 0=even, 1=odd
            # (dc, dr) for each of the 6 hex neighbours
            offsets = [
                (p - 1, -1), (p,  -1),   # top-left,    top-right
                (-1,     0), (1,   0),   # left,         right
                (p - 1, +1), (p,  +1),   # bottom-left,  bottom-right
            ]
            for dc, dr in offsets:
                nr = row + dr
                nc = col_idx + dc        # vectorised across all columns
                if self.toroidal:
                    neighbors[row] += self.cells[nr % rows, nc % cols]
                elif 0 <= nr < rows:
                    valid = (nc >= 0) & (nc < cols)
                    neighbors[row, valid] += self.cells[nr, nc[valid]]

        return neighbors


# ══════════════════════════════════════════ factory ═════════════════
def make_grid(topology: str, cols: int, rows: int, rule: str | None = None) -> BaseGrid:
    """
    Factory: create a grid of the requested topology.
    If rule is None, the topology's DEFAULT_RULE is used.
    """
    if topology == "hex":
        r = rule or HexGrid.DEFAULT_RULE
        return HexGrid(cols, rows, r)
    else:
        r = rule or SquareGrid.DEFAULT_RULE
        return SquareGrid(cols, rows, r)

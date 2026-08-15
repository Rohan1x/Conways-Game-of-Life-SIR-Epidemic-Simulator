"""
sir_grid.py — Stochastic SIR Cellular Automaton for CSE 355 Project.

═══════════════════════════════════════════════════════════════════════
STOCHASTIC vs DETERMINISTIC CELLULAR AUTOMATA
═══════════════════════════════════════════════════════════════════════

Conway's Game of Life is a *deterministic* CA: given the same initial
configuration the evolution is completely fixed — no randomness, same
trajectory every run.  This module implements a *stochastic* CA where
each cell's next state is sampled from a probability distribution.
Two runs from the same initial condition diverge immediately.

═══════════════════════════════════════════════════════════════════════
MONTE CARLO METHOD CONNECTION
═══════════════════════════════════════════════════════════════════════

Each generation we perform a Monte Carlo sweep:

  1. For every Susceptible cell, draw U ~ Uniform(0,1).
     If U < p_inf(k) the cell becomes Infected.
  2. For every Infected cell, draw V ~ Uniform(0,1).
     If V < γ the cell becomes Recovered.

These are independent Bernoulli trials.  By the Law of Large Numbers,
the *aggregate* fractions S(t)/N, I(t)/N, R(t)/N converge (for large
grids) to the solution of the mean-field ODE system:

    dS/dt = -β · S · I / N
    dI/dt =  β · S · I / N  −  γ · I
    dR/dt =  γ · I

This ODE is the classical SIR model (Kermack & McKendrick, 1927).

═══════════════════════════════════════════════════════════════════════
INDEPENDENT-CONTACT (BINOMIAL) INFECTION MODEL
═══════════════════════════════════════════════════════════════════════

Each of the k infected Moore neighbours makes an independent
transmission attempt with probability β per step.  The probability
that *at least one* attempt succeeds is:

    P(S → I) = 1 − (1 − β)^k

This is the complement of "all k neighbours fail to infect", where
each fails independently with probability (1−β).  This model is
called the *independent-contact* or *binomial* model, and it is
equivalent to the Reed-Frost discrete-time epidemic model on a
lattice when the contact network is the Moore neighbourhood.

═══════════════════════════════════════════════════════════════════════
GEOMETRIC RECOVERY
═══════════════════════════════════════════════════════════════════════

Recovery is a Bernoulli trial with success probability γ each step.
The number of steps until recovery is Geometric(γ), which is the
discrete-time analogue of the continuous Exponential distribution.
Its mean is 1/γ generations — the *mean infectious period*.

The basic reproduction number on an infinite toroidal lattice (each
cell has exactly 8 Moore neighbours) is:

    R₀ = β · (1/γ) · 8

    R₀ > 1  →  epidemic grows (I(t) increases initially)
    R₀ < 1  →  epidemic fades out without a major outbreak
    R₀ = 1  →  epidemic threshold

═══════════════════════════════════════════════════════════════════════
IMPLEMENTATION NOTES
═══════════════════════════════════════════════════════════════════════

The step() method is fully vectorised using NumPy and SciPy's
ndimage.convolve for the neighbour count, avoiding Python loops.
All state transitions are applied simultaneously (not sequentially)
so the update is synchronous — the same convention as Conway's Life.
"""

import numpy as np
from scipy.ndimage import convolve

# ══════════════════════════════════════════ state constants ══════════
SUSCEPTIBLE = 0
INFECTED    = 1
RECOVERED   = 2

# ══════════════════════════════════════════ display colours ══════════
COLOR_S = (72,  82, 102)    # muted blue-grey  — healthy / susceptible
COLOR_I = (215, 48,  48)    # bright red        — currently infected
COLOR_R = (68, 158,  95)    # muted green       — recovered / immune

# ══════════════════════════════════════════ Moore kernel ═════════════
# Sum of 3×3 neighbourhood excluding the centre cell.
_MOORE_KERNEL = np.array([
    [1, 1, 1],
    [1, 0, 1],
    [1, 1, 1],
], dtype=np.float64)


class SIRGrid:
    """
    Stochastic SIR cellular automaton on a rectangular grid.

    Cell states
    -----------
    SUSCEPTIBLE (0) : healthy, can become infected
    INFECTED    (1) : infectious, can infect neighbours, can recover
    RECOVERED   (2) : immune, cannot be re-infected (SIR assumption)

    Parameters
    ----------
    cols, rows          : grid dimensions
    transmission_rate β : per-neighbour-per-step infection probability
    recovery_rate γ     : per-step recovery probability for I cells

    Update rule (synchronous)
    -------------------------
    Let k = number of INFECTED Moore neighbours of a cell.

      S → I  with probability  p_inf = 1 − (1−β)^k
      I → R  with probability  γ
      R → R  always (no re-susceptibility in SIR)

    Both transitions are evaluated simultaneously before any state is
    written, so a cell that would recover does not also infect its
    neighbours *after* recovery in the same step.
    """

    def __init__(
        self,
        cols: int,
        rows: int,
        transmission_rate: float = 0.3,
        recovery_rate:     float = 0.1,
    ):
        self.cols = cols
        self.rows = rows
        self.transmission_rate = float(transmission_rate)
        self.recovery_rate     = float(recovery_rate)
        self.toroidal          = True
        self.generation        = 0

        # All cells start susceptible
        self.cells = np.zeros((rows, cols), dtype=np.uint8)

    # ══════════════════════════════════════ simulation ════════════════
    def step(self) -> None:
        """Advance the automaton by one generation (vectorised)."""
        beta  = self.transmission_rate
        gamma = self.recovery_rate
        cells = self.cells

        # ── 1. Count infected neighbours of every cell ────────────────
        # convolve the infected-indicator with the Moore kernel.
        # mode='wrap' implements toroidal boundary; 'constant' = finite.
        infected_indicator = (cells == INFECTED).astype(np.float64)
        mode = "wrap" if self.toroidal else "constant"
        k_infected = convolve(infected_indicator, _MOORE_KERNEL, mode=mode)
        # k_infected[row, col] = number of infected Moore neighbours

        # ── 2. Compute transition probabilities ───────────────────────
        # P(S→I) = 1 − (1−β)^k   (binomial / independent-contact model)
        p_inf = 1.0 - np.power(1.0 - beta, k_infected)

        # ── 3. Sample transitions ─────────────────────────────────────
        rand_s = np.random.random((self.rows, self.cols))
        rand_i = np.random.random((self.rows, self.cols))

        s_mask = cells == SUSCEPTIBLE
        i_mask = cells == INFECTED

        # Cells that get infected this step
        new_infected = s_mask & (rand_s < p_inf)
        # Cells that recover this step
        new_recovered = i_mask & (rand_i < gamma)

        # ── 4. Apply transitions simultaneously ───────────────────────
        next_cells = cells.copy()
        next_cells[new_infected]  = INFECTED
        next_cells[new_recovered] = RECOVERED

        self.cells = next_cells
        self.generation += 1

    # ══════════════════════════════════════ seeding ═══════════════════
    def seed_infection(self, density: float = 0.03) -> None:
        """
        Randomly infect a fraction *density* of Susceptible cells.

        Only affects cells currently in the SUSCEPTIBLE state.
        Useful for introducing the pathogen into a naive population.
        """
        s_indices = np.argwhere(self.cells == SUSCEPTIBLE)
        if len(s_indices) == 0:
            return
        n_seed = max(1, int(density * len(s_indices)))
        chosen = s_indices[np.random.choice(len(s_indices), n_seed, replace=False)]
        for row, col in chosen:
            self.cells[row, col] = INFECTED

    # ══════════════════════════════════════ state helpers ════════════
    def reset(self) -> None:
        """Return all cells to SUSCEPTIBLE state and reset generation counter."""
        self.cells[:] = SUSCEPTIBLE
        self.generation = 0

    def vaccinate_cell(self, col: int, row: int) -> None:
        """
        Set a single cell directly to RECOVERED (vaccinated/immune).

        Silently ignores out-of-range coordinates.
        """
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.cells[row, col] = RECOVERED

    def set_cell_state(self, col: int, row: int, state: int) -> None:
        """
        Set an arbitrary cell to a given state (0, 1, or 2).

        Silently ignores out-of-range coordinates or invalid states.
        """
        if 0 <= row < self.rows and 0 <= col < self.cols:
            if state in (SUSCEPTIBLE, INFECTED, RECOVERED):
                self.cells[row, col] = state

    # ══════════════════════════════════════ analytics ════════════════
    @property
    def counts(self) -> tuple[int, int, int]:
        """Return (S_count, I_count, R_count) absolute cell counts."""
        s = int(np.sum(self.cells == SUSCEPTIBLE))
        i = int(np.sum(self.cells == INFECTED))
        r = int(np.sum(self.cells == RECOVERED))
        return s, i, r

    @property
    def fractions(self) -> tuple[float, float, float]:
        """
        Return (sf, if_, rf) — S/I/R fractions in [0, 1].

        These converge to the ODE solution (S(t)/N, I(t)/N, R(t)/N)
        in the large-grid limit via the Law of Large Numbers.
        """
        total = self.rows * self.cols
        s, i, r = self.counts
        return (s / total, i / total, r / total)

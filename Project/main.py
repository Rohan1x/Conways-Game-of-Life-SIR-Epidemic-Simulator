"""
main.py – Entry point for Conway's Game of Life (CSE 355 Project).

Run:
    python main.py

Requires:
    pip install pygame numpy scipy

THEORETICAL BACKGROUND (CSE 355):
  Conway's Game of Life is a 2-dimensional, binary-state, synchronous
  cellular automaton.  It is Turing-complete: any Turing machine can be
  simulated by an appropriate initial configuration (demonstrated via
  Golly patterns using glider streams as signal carriers and LWSS guns as
  logic gates).

  Key formal concepts demonstrated:
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 1. FINITE-STATE MACHINE (per cell)                                  │
  │    Q = {0, 1}  (dead, alive)                                        │
  │    Alphabet Σ = {0,1,…,8}  (neighbor count)                         │
  │    Transition function: δ(q, σ) → q'  encoded by the Bx/Sy rule    │
  │                                                                     │
  │ 2. SYNCHRONOUS PARALLEL AUTOMATON (global system)                   │
  │    All |Q|^(n×m) cells fire δ simultaneously at each time step t.   │
  │    No cell observes t+1 state during its own t→t+1 update (double   │
  │    buffering enforces this).                                         │
  │                                                                     │
  │ 3. EMERGENT COMPUTATION                                             │
  │    Local, simple rules → global complex behaviour: stable objects,  │
  │    oscillators, spaceships, self-replicators, and universal logic.  │
  │    This is the essence of emergent computation from local automata.  │
  └─────────────────────────────────────────────────────────────────────┘
"""

from game import GameController


def main() -> None:
    controller = GameController()
    controller.run()


if __name__ == "__main__":
    main()

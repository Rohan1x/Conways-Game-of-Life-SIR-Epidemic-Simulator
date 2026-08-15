"""
renderer.py – Pygame rendering for both square and hexagonal topologies,
              with binary, highlight, and heatmap (cell-age) colour modes.
"""

import math
import colorsys
import pygame
import numpy as np
from typing import Optional

from ui_components import Palette

_SQRT3 = math.sqrt(3)

# ══════════════════════════════════════════════ SIR colour palette ═══
# Indexed by cell state: 0=Susceptible, 1=Infected, 2=Recovered
_SIR_PALETTE = np.zeros((3, 3), dtype=np.uint8)
_SIR_PALETTE[0] = [72,  82, 102]   # S — muted blue-grey
_SIR_PALETTE[1] = [215, 48,  48]   # I — bright red
_SIR_PALETTE[2] = [68, 158,  95]   # R — muted green


# ════════════════════════════════════════════════ colour helpers ═════
def _lerp_color(c1: tuple, c2: tuple, t: float) -> tuple:
    """Linear interpolate between two RGB tuples."""
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _age_to_color(age: int, max_age: int = 120) -> tuple:
    """
    Map cell age (consecutive alive generations) to an RGB colour.

    Young  → sky-blue  (hue 210°)
    Middle → violet    (hue 280°)
    Old    → gold      (hue  40°)
    """
    t = min(1.0, age / max_age)
    hue = (210 - t * 170) / 360.0     # 210° → 40°
    sat = 0.85 + 0.15 * (1.0 - t)     # slightly desaturate with age
    val = 0.95
    r, g, b = colorsys.hsv_to_rgb(hue, sat, val)
    return (int(r * 255), int(g * 255), int(b * 255))


def _hex_corners(cx: float, cy: float, r: float, inset: float = 1.0) -> list:
    """6 vertices of a pointy-top hexagon centred at (cx, cy), circumradius r."""
    ri = r - inset
    return [
        (cx + ri * math.cos(math.radians(60 * i + 30)),
         cy + ri * math.sin(math.radians(60 * i + 30)))
        for i in range(6)
    ]


# ════════════════════════════════════════════════ Renderer ══════════
class Renderer:
    """
    Draws the automaton grid and sidebar UI.

    Supports two topologies:
      "square" — rectangular cells drawn as pygame.Rect
      "hex"    — hexagonal cells drawn as pygame.polygon (pointy-top, odd-r offset)

    Supports three colour modes:
      "binary"    — alive=blue, dead=black
      "highlight" — adds born (green) / dying (red) flash
      "heatmap"   — alive cells coloured by consecutive alive generations
    """

    COLOUR_MODES = ("highlight", "heatmap", "binary")

    def __init__(
        self,
        screen:       pygame.Surface,
        grid_rect:    pygame.Rect,
        sidebar_rect: pygame.Rect,
        grid_cols:    int,
        grid_rows:    int,
        topology:     str = "square",
    ):
        self.screen       = screen
        self.grid_rect    = grid_rect
        self.sidebar_rect = sidebar_rect
        self.grid_cols    = grid_cols
        self.grid_rows    = grid_rows
        self.topology     = topology          # "square" | "hex"

        self.show_grid_lines = True
        self.colour_mode     = "highlight"    # see COLOUR_MODES

        self._grid_surf = pygame.Surface((grid_rect.width, grid_rect.height))
        self._recalc_cell_size()

        # Fonts
        self._font_lg   = pygame.font.SysFont("Segoe UI", 22, bold=True)
        self._font_md   = pygame.font.SysFont("Segoe UI", 16)
        self._font_sm   = pygame.font.SysFont("Segoe UI", 13)
        self._font_mono = pygame.font.SysFont("Consolas", 14)

    # ── geometry ─────────────────────────────────────────────────────
    def _recalc_cell_size(self) -> None:
        """Recompute cell/hex metrics from current grid_rect."""
        gw = self.grid_rect.width
        gh = self.grid_rect.height
        if self.topology == "hex":
            # pointy-top hex: total width = cols*sqrt3*r + 0.5*sqrt3*r
            r_w = gw  / (_SQRT3 * self.grid_cols + 0.5 * _SQRT3)
            # total height = rows*1.5*r + 0.5*r
            r_h = gh  / (1.5 * self.grid_rows + 0.5)
            self.hex_r   = min(r_w, r_h) * 0.97
            self.hex_cw  = _SQRT3 * self.hex_r   # column width
            self.hex_rh  = 1.5    * self.hex_r   # row height
        else:
            self.cell_w = max(1, gw // self.grid_cols)
            self.cell_h = max(1, gh // self.grid_rows)

    def set_topology(self, topology: str) -> None:
        self.topology = topology
        self._recalc_cell_size()

    def update_rect(
        self,
        grid_rect:    pygame.Rect,
        sidebar_rect: pygame.Rect,
        screen:       pygame.Surface,
    ) -> None:
        self.grid_rect    = grid_rect
        self.sidebar_rect = sidebar_rect
        self.screen       = screen
        self._grid_surf   = pygame.Surface((grid_rect.width, grid_rect.height))
        self._recalc_cell_size()

    # ── public API ────────────────────────────────────────────────────
    def draw(
        self,
        cells:      np.ndarray,
        born_mask:  np.ndarray,
        dying_mask: np.ndarray,
        age_grid:   np.ndarray,
        widgets:    list,
        info:       dict,
    ) -> None:
        self._draw_background()
        if self.topology == "hex":
            self._draw_hex_grid(cells, born_mask, dying_mask, age_grid)
        else:
            self._draw_square_grid(cells, born_mask, dying_mask, age_grid)
        self._draw_sidebar(widgets, info)

    # ── background ────────────────────────────────────────────────────
    def _draw_background(self) -> None:
        self.screen.fill(Palette.BG)
        pygame.draw.rect(self.screen, Palette.PANEL, self.sidebar_rect)
        pygame.draw.line(
            self.screen, Palette.PANEL_BORDER,
            self.sidebar_rect.topleft, self.sidebar_rect.bottomleft, 1,
        )

    # ── square grid ───────────────────────────────────────────────────
    def _draw_square_grid(
        self,
        cells:      np.ndarray,
        born_mask:  np.ndarray,
        dying_mask: np.ndarray,
        age_grid:   np.ndarray,
    ) -> None:
        gs   = self._grid_surf
        cw   = self.cell_w
        ch   = self.cell_h
        mode = self.colour_mode
        gs.fill(Palette.CELL_DEAD)

        inset = 1 if self.show_grid_lines else 0

        rows, cols = cells.shape
        for row in range(rows):
            for col in range(cols):
                state = cells[row, col]
                dying = dying_mask[row, col]
                born  = born_mask[row, col]

                if state == 0 and not (mode == "highlight" and dying):
                    continue

                px = col * cw + inset
                py = row * ch + inset
                pw = cw - inset
                ph = ch - inset

                if mode == "heatmap":
                    age = int(age_grid[row, col])
                    color = _age_to_color(age) if state else Palette.CELL_DEAD
                elif mode == "highlight":
                    if born:
                        color = Palette.CELL_BORN
                    elif dying:
                        color = Palette.CELL_DYING
                    else:
                        color = Palette.CELL_ALIVE
                else:   # binary
                    color = Palette.CELL_ALIVE

                pygame.draw.rect(gs, color, (px, py, pw, ph))

        self.screen.blit(gs, self.grid_rect.topleft)
        pygame.draw.rect(self.screen, Palette.PANEL_BORDER, self.grid_rect, 1)

    # ── hex grid ──────────────────────────────────────────────────────
    def _draw_hex_grid(
        self,
        cells:      np.ndarray,
        born_mask:  np.ndarray,
        dying_mask: np.ndarray,
        age_grid:   np.ndarray,
    ) -> None:
        gs   = self._grid_surf
        mode = self.colour_mode
        gs.fill(Palette.CELL_DEAD)

        hex_r = self.hex_r
        cw    = self.hex_cw
        rh    = self.hex_rh
        inset = 1.5 if self.show_grid_lines else 0.5

        rows, cols = cells.shape
        for row in range(rows):
            offset = cw / 2 if row % 2 == 1 else 0.0
            for col in range(cols):
                state = cells[row, col]
                dying = dying_mask[row, col]
                born  = born_mask[row, col]

                if state == 0 and not (mode == "highlight" and dying):
                    continue

                # Centre in local (grid_surf) coordinates
                cx = hex_r + col * cw + offset
                cy = hex_r + row * rh

                if mode == "heatmap":
                    color = _age_to_color(int(age_grid[row, col])) if state else Palette.CELL_DEAD
                elif mode == "highlight":
                    if born:
                        color = Palette.CELL_BORN
                    elif dying:
                        color = Palette.CELL_DYING
                    else:
                        color = Palette.CELL_ALIVE
                else:
                    color = Palette.CELL_ALIVE

                pts = _hex_corners(cx, cy, hex_r, inset)
                pygame.draw.polygon(gs, color, pts)

        self.screen.blit(gs, self.grid_rect.topleft)
        pygame.draw.rect(self.screen, Palette.PANEL_BORDER, self.grid_rect, 1)

    # ── sidebar ───────────────────────────────────────────────────────
    def _draw_sidebar(self, widgets: list, info: dict) -> None:
        sx = self.sidebar_rect.x + 16
        sw = self.sidebar_rect.width - 32
        y  = self.sidebar_rect.y + 18

        # Title
        self.screen.blit(
            self._font_lg.render("Game of Life", True, Palette.TEXT_ACCENT), (sx, y)
        )
        y += 28
        self.screen.blit(
            self._font_sm.render("CSE 355 — Cellular Automaton", True, Palette.TEXT_DIM),
            (sx, y)
        )
        y += 26
        self._hline(sx, y, sw); y += 14

        # Stats
        self._stat("Generation",  f"{info.get('generation', 0):,}",       sx, y, sw); y += 22
        self._stat("Alive cells", f"{info.get('alive', 0):,}",            sx, y, sw); y += 22
        density = info.get('alive', 0) / max(1, info.get('total', 1)) * 100
        self._stat("Density",     f"{density:.1f}%",                       sx, y, sw); y += 22
        self._stat("Speed",       f"{info.get('speed', 10)} gen/s",        sx, y, sw); y += 22
        self._stat("Boundary",
                   "Toroidal" if info.get("toroidal") else "Finite",        sx, y, sw); y += 22
        self._stat("Topology",    info.get("topology", "Square"),
                   sx, y, sw, val_color=Palette.CELL_BORN);                            y += 22
        self._stat("Rule",        info.get("rule", "B3/S23"),
                   sx, y, sw, val_color=Palette.CELL_BORN);                            y += 28

        self._hline(sx, y, sw); y += 14

        # Widgets — two passes so open dropdown panels always float on top
        legend_top = self.sidebar_rect.bottom - 90
        # Pass 1: everything except dropdowns
        for w in widgets:
            if not hasattr(w, "_open"):
                w.draw(self.screen)
        # Pass 2: dropdowns drawn last so their panels cover any widget beneath them.
        # Force upward opening (screen_bottom = widget's own bottom → space_below = 0)
        # so the panel opens into the empty stats area above, never into the
        # widgets below (insert button, rule dropdown, save/load, legend).
        for w in widgets:
            if hasattr(w, "_open"):
                w.draw(self.screen, screen_bottom=w.rect.bottom)

        # Legend
        ly = legend_top
        self._hline(sx, ly, sw); ly += 10
        mode = info.get("colour_mode", "highlight")
        if mode == "heatmap":
            legend = [(Palette.CELL_ALIVE, "Young"), (_age_to_color(60), "Mid"),
                      (_age_to_color(120),  "Old")]
        else:
            legend = [(Palette.CELL_ALIVE, "Alive"),
                      (Palette.CELL_BORN,  "Born"),
                      (Palette.CELL_DYING, "Dying")]
        for color, name in legend:
            pygame.draw.rect(self.screen, color, (sx, ly + 3, 12, 12), border_radius=2)
            self.screen.blit(
                self._font_sm.render(name, True, Palette.TEXT_DIM), (sx + 18, ly)
            )
            ly += 22

        # Bottom hint bar
        hints = "Space: play/pause  .  period: step  .  R: random  .  C: clear  .  X: topology"
        h_surf = self._font_sm.render(hints, True, Palette.TEXT_DIM)
        self.screen.blit(
            h_surf,
            (self.screen.get_width() // 2 - h_surf.get_width() // 2,
             self.screen.get_height() - 20),
        )

    # ── coordinate mapping ────────────────────────────────────────────
    def cell_from_mouse(self, mx: int, my: int) -> Optional[tuple[int, int]]:
        """Convert screen (mx, my) → (col, row).  Returns None if outside grid."""
        if self.topology == "hex":
            return self._hex_cell_from_mouse(mx, my)
        return self._square_cell_from_mouse(mx, my)

    def _square_cell_from_mouse(self, mx: int, my: int) -> Optional[tuple[int, int]]:
        lx = mx - self.grid_rect.x
        ly = my - self.grid_rect.y
        if lx < 0 or ly < 0 or lx >= self.grid_rect.width or ly >= self.grid_rect.height:
            return None
        col = lx // self.cell_w
        row = ly // self.cell_h
        if 0 <= col < self.grid_cols and 0 <= row < self.grid_rows:
            return col, row
        return None

    def _hex_cell_from_mouse(self, mx: int, my: int) -> Optional[tuple[int, int]]:
        """
        Robust hex hit-detection: compute nearest hex centre among candidates.

        Approach:
          1. Rough row estimate from y coordinate.
          2. Check ±1 row candidates (because hex rows overlap vertically).
          3. For each candidate row, check ±1 column candidates.
          4. Return the cell whose centre is closest, if within hex_r.
        """
        lx = mx - self.grid_rect.x
        ly = my - self.grid_rect.y
        if lx < 0 or ly < 0 or lx >= self.grid_rect.width or ly >= self.grid_rect.height:
            return None

        hex_r = self.hex_r
        cw    = self.hex_cw
        rh    = self.hex_rh

        raw_row = (ly - hex_r) / rh
        best      = None
        best_dist = float("inf")

        for dr in (-1, 0, 1):
            row = int(round(raw_row)) + dr
            if not (0 <= row < self.grid_rows):
                continue
            offset = cw / 2 if row % 2 == 1 else 0.0
            raw_col = (lx - hex_r - offset) / cw
            for dc in (-1, 0, 1):
                col = int(round(raw_col)) + dc
                if not (0 <= col < self.grid_cols):
                    continue
                cx = hex_r + col * cw + offset
                cy = hex_r + row * rh
                d2 = (lx - cx) ** 2 + (ly - cy) ** 2
                if d2 < best_dist:
                    best_dist = d2
                    best      = (col, row)

        # Accept only if click is within the circumscribed circle
        if best is not None and best_dist <= hex_r ** 2:
            return best
        return None

    # ── SIR rendering ─────────────────────────────────────────────────
    def draw_sir_grid(self, cells: np.ndarray) -> None:
        """
        Fast numpy SIR 3-state rendering via surfarray.

        Uses fancy indexing into _SIR_PALETTE to convert the uint8 state
        array directly into an (rows, cols, 3) RGB array, then blits it
        scaled to the grid_rect.  This avoids any Python-level per-cell
        loops and runs in near-native speed.
        """
        rgb  = _SIR_PALETTE[cells]                          # (rows, cols, 3)
        surf = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2))  # (cols, rows, 3)
        scaled = pygame.transform.scale(surf, (self.grid_rect.width, self.grid_rect.height))
        self.screen.blit(scaled, self.grid_rect.topleft)
        pygame.draw.rect(self.screen, Palette.PANEL_BORDER, self.grid_rect, 1)

    def draw_sir_background(self) -> None:
        """Fill background and sidebar panel — same as _draw_background."""
        self._draw_background()

    # ── helpers ───────────────────────────────────────────────────────
    def _hline(self, x: int, y: int, w: int) -> None:
        pygame.draw.line(self.screen, Palette.SEPARATOR, (x, y), (x + w, y))

    def _stat(
        self,
        label: str,
        value: str,
        x: int,
        y: int,
        width: int,
        lbl_color: tuple = Palette.TEXT_DIM,
        val_color: tuple = Palette.TEXT_ACCENT,
    ) -> None:
        self.screen.blit(self._font_sm.render(label, True, lbl_color), (x, y))
        v = self._font_sm.render(value, True, val_color)
        self.screen.blit(v, v.get_rect(topright=(x + width, y)))

    def get_fonts(self) -> dict:
        return {
            "lg":   self._font_lg,
            "md":   self._font_md,
            "sm":   self._font_sm,
            "mono": self._font_mono,
        }

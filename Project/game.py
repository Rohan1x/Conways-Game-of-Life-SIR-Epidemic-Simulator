"""
game.py – GameController: orchestrates Grid, Renderer, and UI widgets.

Supports runtime switching between square (Moore 8-neighbor) and hexagonal
(6-neighbor odd-r offset) topologies, three colour modes, and all controls
from the original implementation.
"""

import pygame
import pickle
import os
from collections import deque
from typing import Optional

from grid         import BaseGrid, SquareGrid, HexGrid, make_grid
from renderer     import Renderer
from ui_components import (
    Button, ToggleButton, Slider, DropdownMenu,
    Palette,
)
from easter_egg   import EasterEgg
from patterns     import (
    PATTERNS, PATTERN_CATEGORIES,
    SQUARE_RULES, HEX_RULES, PRESET_RULES,
)
from sir_grid import SIRGrid, SUSCEPTIBLE, INFECTED, RECOVERED, COLOR_S, COLOR_I, COLOR_R

# ══════════════════════════════════════ layout ══════════════════════
WINDOW_W  = 1280
WINDOW_H  = 750
SIDEBAR_W = 270
GRID_PAD  = 10

GRID_COLS = 100
GRID_ROWS = 65

DEFAULT_SPEED = 10
MAX_SPEED     = 60
MIN_SPEED     = 1

SAVE_FILE = "gol_save.pkl"


class GameController:
    """Top-level controller.  Call .run() to enter the event loop."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Conway's Game of Life – CSE 355")
        self.screen = pygame.display.set_mode(
            (WINDOW_W, WINDOW_H), pygame.RESIZABLE
        )
        self.clock = pygame.time.Clock()

        # ── layout rects ─────────────────────────────────────────────
        self._compute_rects(WINDOW_W, WINDOW_H)

        # ── grid (start square) ──────────────────────────────────────
        self.topology = "square"
        self.grid: BaseGrid = SquareGrid(GRID_COLS, GRID_ROWS, "B3/S23")

        # ── renderer ─────────────────────────────────────────────────
        self.renderer = Renderer(
            self.screen, self.grid_rect, self.sidebar_rect,
            GRID_COLS, GRID_ROWS, topology="square",
        )
        fonts = self.renderer.get_fonts()

        # ── simulation state ─────────────────────────────────────────
        self.running   = False
        self.speed     = float(DEFAULT_SPEED)
        self._accum    = 0.0
        self._mouse_down      = False
        self._last_toggled: Optional[tuple] = None
        self._insert_armed    = False
        self._status_message  = ""
        self._status_timer    = 0

        # ── easter egg ───────────────────────────────────────────────
        self.easter = EasterEgg(GRID_COLS, GRID_ROWS)

        # ── SIR epidemic mode ─────────────────────────────────────────
        self.mode             = "gol"           # "gol" | "sir"
        self.sir_grid: SIRGrid | None = None
        self._sir_history: deque = deque(maxlen=200)   # (sf, if_, rf) per gen
        self._vaccinate_mode  = False
        self._theory_visible  = False
        self._sir_mouse_down  = False
        self._sir_last_cell: tuple | None = None

        # ── build UI ─────────────────────────────────────────────────
        self._build_ui(fonts)
        self._build_sir_ui(fonts)

    # ═══════════════════════════════════ layout ══════════════════════
    def _compute_rects(self, w: int, h: int) -> None:
        gw = w - SIDEBAR_W - GRID_PAD * 2
        gh = h - GRID_PAD * 2 - 26
        self.grid_rect    = pygame.Rect(GRID_PAD, GRID_PAD, gw, gh)
        self.sidebar_rect = pygame.Rect(w - SIDEBAR_W, 0, SIDEBAR_W, h)

    # ═══════════════════════════════════ UI build ════════════════════
    def _build_ui(self, fonts: dict) -> None:
        fm  = fonts["md"]
        fsm = fonts["sm"]
        sx  = self.sidebar_rect.x + 16
        sw  = self.sidebar_rect.width - 32
        # Stats block in renderer ends at sidebar.y + 260 (Title + Subtitle +
        # hline + 7 stat rows + hline).  Start widgets just below that.
        y   = self.sidebar_rect.y + 262

        hw = (sw - 4) // 2

        # ── Play / Step ──────────────────────────────────────────────
        self.btn_play = ToggleButton(
            rect=(sx, y, hw, 34), label="Play", font=fm,
            active=False, callback=self._toggle_play,
            color_active=Palette.BTN_SUCCESS,
            color_hover=Palette.BTN_SUCCESS_H,
        )
        self.btn_step = Button(
            rect=(sx + hw + 4, y, hw, 34), label="Step", font=fm,
            callback=self._do_step,
        )
        y += 40

        # ── Reset / Clear / Random ───────────────────────────────────
        tw = (sw - 8) // 3
        self.btn_reset  = Button(
            rect=(sx, y, tw, 28), label="Reset", font=fsm,
            callback=self._reset,
            color_normal=Palette.BTN_DANGER,
            color_hover=Palette.BTN_DANGER_H,
            color_active=Palette.BTN_DANGER,
        )
        self.btn_clear  = Button(
            rect=(sx + tw + 4, y, tw, 28), label="Clear", font=fsm,
            callback=self._clear,
        )
        self.btn_random = Button(
            rect=(sx + (tw + 4)*2, y, tw, 28), label="Random", font=fsm,
            callback=self._randomize,
        )
        y += 38

        # ── Speed slider ─────────────────────────────────────────────
        y += 12
        self.slider_speed = Slider(
            rect=(sx, y + 18, sw, 8), min_val=MIN_SPEED, max_val=MAX_SPEED,
            value=self.speed, label="Speed (gen/s)", font=fsm,
            fmt="{:.0f}", integer=True,
        )
        y += 48

        # ── Feature toggles row 1 ────────────────────────────────────
        self.btn_toroidal = ToggleButton(
            rect=(sx, y, hw, 28), label="Toroidal", font=fsm,
            active=self.grid.toroidal, callback=self._toggle_toroidal,
        )
        self.btn_gridlines = ToggleButton(
            rect=(sx + hw + 4, y, hw, 28), label="Grid Lines", font=fsm,
            active=self.renderer.show_grid_lines, callback=self._toggle_gridlines,
        )
        y += 34

        # ── Topology / Colour mode row ───────────────────────────────
        self.btn_topology = ToggleButton(
            rect=(sx, y, hw, 28), label="Hex Mode", font=fsm,
            active=False, callback=self._toggle_topology,
        )
        self.btn_heatmap = Button(
            rect=(sx + hw + 4, y, hw, 28), label="Colour Mode", font=fsm,
            callback=self._cycle_colour_mode,
        )
        y += 38

        # ── Pattern dropdown ─────────────────────────────────────────
        all_pats = (
            PATTERN_CATEGORIES["Classic"] +
            PATTERN_CATEGORIES["Computational"] +
            PATTERN_CATEGORIES["Hex"]
        )
        self.dropdown_pattern = DropdownMenu(
            rect=(sx, y, sw, 28), options=all_pats, font=fsm,
        )
        y += 34
        self.btn_insert = Button(
            rect=(sx, y, sw, 28), label="Insert Pattern (click grid)", font=fsm,
            callback=self._arm_pattern_insert,
        )
        y += 36

        # ── Rule dropdown ─────────────────────────────────────────────
        self._square_rule_names = list(SQUARE_RULES.keys())
        self._hex_rule_names    = list(HEX_RULES.keys())
        self.dropdown_rule = DropdownMenu(
            rect=(sx, y, sw, 28),
            options=self._square_rule_names,
            font=fsm,
        )
        y += 34

        # ── Save / Load ───────────────────────────────────────────────
        self.btn_save = Button(
            rect=(sx, y, hw, 28), label="Save", font=fsm, callback=self._save_state,
        )
        self.btn_load = Button(
            rect=(sx + hw + 4, y, hw, 28), label="Load", font=fsm, callback=self._load_state,
        )

        self._all_widgets = [
            self.btn_play, self.btn_step,
            self.btn_reset, self.btn_clear, self.btn_random,
            self.slider_speed,
            self.btn_toroidal, self.btn_gridlines,
            self.btn_topology, self.btn_heatmap,
            self.dropdown_pattern, self.btn_insert,
            self.dropdown_rule,
            self.btn_save, self.btn_load,
        ]

        # ── Epidemic Simulation mode button ───────────────────────────
        _y_epi = self.btn_save.rect.bottom + 8
        self.btn_epidemic = Button(
            rect=(sx, _y_epi, sw, 30), label="▸  Epidemic Simulation", font=fsm,
            callback=self._switch_to_sir,
            color_normal=(38, 28, 55),
            color_hover=(55, 42, 80),
            color_active=Palette.BTN_ACTIVE,
        )
        self._all_widgets.append(self.btn_epidemic)

    # ═══════════════════════════════════ SIR UI build ════════════════
    def _build_sir_ui(self, fonts: dict) -> None:
        """
        Build all SIR-specific sidebar widgets.

        All positions are relative to sidebar_rect so they shift correctly
        on window resize (they live in _all_widgets alongside GoL widgets).
        """
        fsm = fonts["sm"]
        fm  = fonts["md"]
        sx  = self.sidebar_rect.x + 16
        sw  = self.sidebar_rect.width - 32
        hw  = (sw - 4) // 2
        sy  = self.sidebar_rect.y   # base y (= 0)

        # ── Play / Step ──────────────────────────────────────────────
        btn_sir_play = ToggleButton(
            rect=(sx, sy + 160, hw, 34), label="Play", font=fm,
            active=False, callback=self._toggle_sir_play,
            color_active=Palette.BTN_SUCCESS,
            color_hover=Palette.BTN_SUCCESS_H,
        )
        btn_sir_step = Button(
            rect=(sx + hw + 4, sy + 160, hw, 34), label="Step", font=fm,
            callback=self._do_sir_step,
        )

        # ── Reset / Seed ─────────────────────────────────────────────
        btn_sir_reset = Button(
            rect=(sx, sy + 200, hw, 28), label="Reset", font=fsm,
            callback=self._sir_reset,
            color_normal=Palette.BTN_DANGER,
            color_hover=Palette.BTN_DANGER_H,
            color_active=Palette.BTN_DANGER,
        )
        btn_sir_seed = Button(
            rect=(sx + hw + 4, sy + 200, hw, 28), label="Seed", font=fsm,
            callback=self._sir_seed,
        )

        # ── Speed slider ─────────────────────────────────────────────
        slider_sir_speed = Slider(
            rect=(sx, sy + 256, sw, 8), min_val=MIN_SPEED, max_val=MAX_SPEED,
            value=self.speed, label="Speed (gen/s)", font=fsm,
            fmt="{:.0f}", integer=True,
        )

        # ── Infection rate slider ─────────────────────────────────────
        slider_infection = Slider(
            rect=(sx, sy + 306, sw, 8), min_val=0.01, max_val=1.0,
            value=0.3, label="Infection Rate β", font=fsm,
            fmt="{:.2f}",
        )

        # ── Recovery rate slider ──────────────────────────────────────
        slider_recovery = Slider(
            rect=(sx, sy + 356, sw, 8), min_val=0.01, max_val=0.50,
            value=0.1, label="Recovery Rate γ", font=fsm,
            fmt="{:.2f}",
        )

        # ── Vaccinate toggle ─────────────────────────────────────────
        btn_vaccinate = ToggleButton(
            rect=(sx, sy + 386, sw, 28), label="💉 Vaccinate Mode", font=fsm,
            active=False, callback=self._toggle_vaccinate,
            color_active=(25, 95, 65),
            color_hover=(35, 120, 80),
        )

        # ── Theory toggle ─────────────────────────────────────────────
        btn_theory = ToggleButton(
            rect=(sx, sy + 422, sw, 28), label="Theory & Info", font=fsm,
            active=False, callback=self._toggle_theory,
        )

        # ── Back to GoL ───────────────────────────────────────────────
        btn_back_gol = Button(
            rect=(sx, sy + 458, sw, 28), label="← Game of Life", font=fsm,
            callback=self._switch_to_gol,
            color_normal=(35, 45, 65),
            color_hover=(50, 65, 95),
        )

        # ── Mini chart rect ───────────────────────────────────────────
        self._sir_chart_rect = pygame.Rect(sx, sy + 496, sw, 110)

        # Store references to rate sliders for parameter sync
        self.slider_infection = slider_infection
        self.slider_recovery  = slider_recovery
        self.slider_sir_speed = slider_sir_speed
        self.btn_sir_play     = btn_sir_play
        self.btn_vaccinate    = btn_vaccinate
        self.btn_theory       = btn_theory

        self._sir_widgets = [
            btn_sir_play, btn_sir_step,
            btn_sir_reset, btn_sir_seed,
            slider_sir_speed,
            slider_infection,
            slider_recovery,
            btn_vaccinate,
            btn_theory,
            btn_back_gol,
        ]
        # NOTE: _sir_widgets intentionally NOT added to _all_widgets.
        # They live in a completely separate list so the GoL renderer
        # never sees them, and the SIR renderer never sees GoL widgets.

    # ═══════════════════════════════════ main loop ═══════════════════
    def run(self) -> None:
        while True:
            dt = self.clock.tick(60) / 1000.0
            self._handle_events()
            self._update(dt)
            self._render()

    # ═══════════════════════════════════ events ══════════════════════
    def _handle_events(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        # Only update widgets relevant to the current mode
        active_widgets = self._sir_widgets if self.mode == "sir" else self._all_widgets
        for w in active_widgets:
            if hasattr(w, "update"):
                w.update(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit

            if event.type == pygame.VIDEORESIZE:
                self._on_resize(event.w, event.h)
                continue

            # Route to SIR handler when in epidemic mode
            if self.mode == "sir":
                self._handle_sir_event(event)
                continue

            if event.type == pygame.KEYDOWN:
                self._handle_key(event)
                continue

            # ── Mouse on grid ────────────────────────────────────────
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cell = self.renderer.cell_from_mouse(*event.pos)
                if cell:
                    # Easter egg click navigation takes priority
                    if self.easter.is_active:
                        mid_x   = self.grid_rect.x + self.grid_rect.width // 2
                        forward = event.pos[0] >= mid_x
                        self.easter.handle_grid_click(forward=forward)
                        continue
                    if self._insert_armed:
                        self._insert_pattern(*cell)
                        self._insert_armed = False
                    else:
                        col, row = cell
                        self.grid.toggle_cell(col, row)
                        self._last_toggled = cell
                        self._mouse_down = True
                    continue

            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self._mouse_down   = False
                self._last_toggled = None

            if event.type == pygame.MOUSEMOTION and self._mouse_down:
                cell = self.renderer.cell_from_mouse(*event.pos)
                if cell and cell != self._last_toggled:
                    self.grid.set_cell(cell[0], cell[1], 1)
                    self._last_toggled = cell
                continue

            # ── Slider ───────────────────────────────────────────────
            if self.slider_speed.handle_event(event):
                self.speed = float(self.slider_speed.value)
                continue

            # ── Rule dropdown ────────────────────────────────────────
            # Track open state BEFORE handling so we know if a dropdown
            # was absorbing input (prevents clicks leaking through to
            # buttons whose rects are covered by an open panel).
            any_dropdown_was_open = (
                self.dropdown_rule._open or self.dropdown_pattern._open
            )

            result = self.dropdown_rule.handle_event(event)
            if result:
                rule_map = HEX_RULES if self.topology == "hex" else SQUARE_RULES
                if result in rule_map:
                    self._apply_rule(rule_map[result][0])
                continue

            # ── Pattern dropdown ─────────────────────────────────────
            self.dropdown_pattern.handle_event(event)

            # ── Buttons ──────────────────────────────────────────────
            # Skip if a dropdown was open — its panel may cover buttons and
            # we don't want phantom button presses from clicks on list items.
            if not any_dropdown_was_open:
                for w in self._all_widgets:
                    if isinstance(w, Button):
                        w.handle_event(event)

    def _handle_key(self, event: pygame.event.Event) -> None:
        mods = pygame.key.get_mods()
        k    = event.key

        # ── easter egg key handler (runs before normal keys) ─────────
        action = self.easter.handle_keydown(event)
        if action == "triggered":
            # Portrait is a pure visual overlay — CA grid is untouched
            self.running = False
            self.btn_play.active = False
            self.btn_play.label  = "Play"
            return
        if action == "dismiss":
            return   # just removes the overlay; CA resumes as normal

        if k == pygame.K_SPACE:
            self._toggle_play()

        elif k in (pygame.K_PERIOD, pygame.K_RIGHT):
            self._do_step()
            self.btn_step.flash()

        elif k == pygame.K_r and not (mods & pygame.KMOD_CTRL):
            self._randomize()

        elif k == pygame.K_c and not (mods & pygame.KMOD_CTRL):
            self._clear()

        elif k == pygame.K_t:
            self._toggle_toroidal()

        elif k == pygame.K_g:
            self._toggle_gridlines()

        elif k == pygame.K_h:
            self._cycle_colour_mode()

        elif k == pygame.K_x:                          # X → switch topology
            self._toggle_topology()
            self.btn_topology.active = (self.topology == "hex")

        elif k in (pygame.K_PLUS, pygame.K_EQUALS):
            self.speed = min(MAX_SPEED, self.speed + 5)
            self.slider_speed.value = self.speed

        elif k == pygame.K_MINUS:
            self.speed = max(MIN_SPEED, self.speed - 5)
            self.slider_speed.value = self.speed

        elif k == pygame.K_s and (mods & pygame.KMOD_CTRL):
            self._save_state()

        elif k == pygame.K_l and (mods & pygame.KMOD_CTRL):
            self._load_state()


    def _handle_sir_event(self, event: pygame.event.Event) -> None:
        """Handle pygame events while in SIR epidemic mode."""

        if event.type == pygame.KEYDOWN:
            # Easter egg key handler runs first
            action = self.easter.handle_keydown(event)
            if action == "triggered":
                self.running = False
                self.btn_sir_play.active = False
                self.btn_sir_play.label  = "Play"
                return
            if action == "dismiss":
                return

            k = event.key
            if k == pygame.K_ESCAPE:
                if self._theory_visible:
                    self._theory_visible = False
                    self.btn_theory.active = False
                # else: nothing to do
            elif k == pygame.K_SPACE:
                self._toggle_sir_play()
            elif k in (pygame.K_PERIOD, pygame.K_RIGHT):
                self._do_sir_step()
            elif k == pygame.K_t:
                self._toggle_theory()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Easter egg click navigation
            if self.easter.is_active:
                mid_x   = self.grid_rect.x + self.grid_rect.width // 2
                forward = event.pos[0] >= mid_x
                self.easter.handle_grid_click(forward=forward)
                return

            # Cell interaction
            cell = self.renderer.cell_from_mouse(*event.pos)
            if cell:
                col, row = cell
                if self._vaccinate_mode:
                    self.sir_grid.vaccinate_cell(col, row)
                else:
                    current = int(self.sir_grid.cells[row, col])
                    self.sir_grid.set_cell_state(col, row, (current + 1) % 3)
                self._sir_mouse_down = True
                self._sir_last_cell  = cell
                return

            # Sliders
            if self.slider_sir_speed.handle_event(event):
                self.speed = float(self.slider_sir_speed.value)
                return
            if self.slider_infection.handle_event(event):
                if self.sir_grid:
                    self.sir_grid.transmission_rate = self.slider_infection.value
                return
            if self.slider_recovery.handle_event(event):
                if self.sir_grid:
                    self.sir_grid.recovery_rate = self.slider_recovery.value
                return

            # SIR buttons
            for w in self._sir_widgets:
                if isinstance(w, Button):
                    w.handle_event(event)
            return

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._sir_mouse_down = False
            self._sir_last_cell  = None
            # Release slider drags
            self.slider_sir_speed.handle_event(event)
            self.slider_infection.handle_event(event)
            self.slider_recovery.handle_event(event)
            # Fire any button whose callback was pending (buttons trigger on MOUSEUP)
            for w in self._sir_widgets:
                if isinstance(w, Button):
                    w.handle_event(event)
            return

        if event.type == pygame.MOUSEMOTION:
            if self._sir_mouse_down and self.sir_grid:
                cell = self.renderer.cell_from_mouse(*event.pos)
                if cell and cell != self._sir_last_cell:
                    col, row = cell
                    if self._vaccinate_mode:
                        self.sir_grid.vaccinate_cell(col, row)
                    else:
                        # Drag-paint: set cells to INFECTED (same as initial click)
                        self.sir_grid.set_cell_state(col, row, INFECTED)
                    self._sir_last_cell = cell
            # Forward to sliders for drag updates
            self.slider_sir_speed.handle_event(event)
            if self.slider_sir_speed._dragging:
                self.speed = float(self.slider_sir_speed.value)
            self.slider_infection.handle_event(event)
            if self.slider_infection._dragging and self.sir_grid:
                self.sir_grid.transmission_rate = self.slider_infection.value
            self.slider_recovery.handle_event(event)
            if self.slider_recovery._dragging and self.sir_grid:
                self.sir_grid.recovery_rate = self.slider_recovery.value
            return

    # ═══════════════════════════════════ update ══════════════════════
    def _update(self, dt: float) -> None:
        if self.running:
            self._accum += dt
            interval = 1.0 / max(1, self.speed)
            while self._accum >= interval:
                if self.mode == "sir" and self.sir_grid:
                    self.sir_grid.step()
                    self._sir_history.append(self.sir_grid.fractions)
                else:
                    self.grid.step()
                self._accum -= interval

        if self._status_timer > 0:
            self._status_timer -= 1

        self.easter.update()

    # ═══════════════════════════════════ render ══════════════════════
    def _render(self) -> None:
        if self.mode == "sir":
            self._render_sir()
            return

        info = {
            "generation":  self.grid.generation,
            "alive":       self.grid.alive_count,
            "total":       self.grid.cols * self.grid.rows,
            "speed":       int(self.speed),
            "toroidal":    self.grid.toroidal,
            "topology":    self.grid.topology_name,
            "rule":        self.grid.rule_string,
            "colour_mode": self.renderer.colour_mode,
        }
        # Hide Save/Load while any dropdown is open so they don't overlap the list
        any_open = self.dropdown_rule._open or self.dropdown_pattern._open
        render_widgets = [
            w for w in self._all_widgets
            if not (any_open and w in (self.btn_save, self.btn_load))
        ]
        self.renderer.draw(
            cells      = self.grid.cells,
            born_mask  = self.grid.born_mask,
            dying_mask = self.grid.dying_mask,
            age_grid   = self.grid.age_grid,
            widgets    = render_widgets,
            info       = info,
        )

        if self._insert_armed:
            self._draw_banner("Click on the grid to place the pattern",
                              Palette.CELL_BORN)

        if self._status_timer > 0 and self._status_message:
            self._draw_banner(self._status_message, Palette.CELL_ALIVE)

        self._draw_easter_egg_overlay()

        pygame.display.flip()

    # ═══════════════════════════════════ SIR render ══════════════════
    def _render_sir(self) -> None:
        """Full render pass for SIR epidemic mode."""
        if not self.sir_grid:
            return
        self.renderer._draw_background()
        self.renderer.draw_sir_grid(self.sir_grid.cells)
        self._draw_sir_sidebar()
        if self._theory_visible:
            self._draw_theory_overlay()
        self._draw_easter_egg_overlay()
        pygame.display.flip()

    def _draw_sir_sidebar(self) -> None:
        """Draw the entire SIR sidebar: stats, widgets, chart, legend."""
        fonts = self.renderer.get_fonts()
        font_lg = fonts["lg"]
        font_md = fonts["md"]
        font_sm = fonts["sm"]

        sx  = self.sidebar_rect.x + 16
        sw  = self.sidebar_rect.width - 32
        sy  = self.sidebar_rect.y

        # ── Title block ───────────────────────────────────────────────
        self.screen.blit(
            font_lg.render("SIR Epidemic Mode", True, Palette.TEXT_ACCENT),
            (sx, sy + 12),
        )
        self.screen.blit(
            font_sm.render("Stochastic Cellular Automaton", True, Palette.TEXT_DIM),
            (sx, sy + 40),
        )

        # ── Separator ─────────────────────────────────────────────────
        pygame.draw.line(self.screen, Palette.SEPARATOR,
                         (sx, sy + 58), (sx + sw, sy + 58))

        # ── Stats ─────────────────────────────────────────────────────
        gen = self.sir_grid.generation if self.sir_grid else 0
        sf, if_, rf = self.sir_grid.fractions if self.sir_grid else (1.0, 0.0, 0.0)

        def stat_row(label, value, y, val_color=Palette.TEXT_ACCENT):
            self.screen.blit(font_sm.render(label, True, Palette.TEXT_DIM), (sx, y))
            v = font_sm.render(value, True, val_color)
            self.screen.blit(v, v.get_rect(topright=(sx + sw, y)))

        stat_row("Generation", f"{gen:,}", sy + 72)

        # S row with coloured square
        sq_y = sy + 90
        for color, frac, label in [
            (COLOR_S, sf,  f"S (Susceptible) {sf:.1%}"),
            (COLOR_I, if_, f"I (Infected)    {if_:.1%}"),
            (COLOR_R, rf,  f"R (Recovered)   {rf:.1%}"),
        ]:
            pygame.draw.rect(self.screen, color, (sx, sq_y + 2, 10, 10), border_radius=2)
            self.screen.blit(font_sm.render(label, True, Palette.TEXT), (sx + 15, sq_y))
            sq_y += 20

        # ── Separator ─────────────────────────────────────────────────
        pygame.draw.line(self.screen, Palette.SEPARATOR,
                         (sx, sy + 150), (sx + sw, sy + 150))

        # ── SIR widgets ───────────────────────────────────────────────
        for w in self._sir_widgets:
            w.draw(self.screen)

        # ── Population dynamics chart ─────────────────────────────────
        self._draw_sir_chart(self.screen, self._sir_chart_rect)

        # ── Legend ────────────────────────────────────────────────────
        ly = self.sidebar_rect.bottom - 72
        pygame.draw.line(self.screen, Palette.SEPARATOR,
                         (sx, ly), (sx + sw, ly))
        ly += 8
        for color, name in [(COLOR_S, "Susceptible"), (COLOR_I, "Infected"), (COLOR_R, "Recovered")]:
            pygame.draw.rect(self.screen, color, (sx, ly + 2, 10, 10), border_radius=2)
            self.screen.blit(font_sm.render(name, True, Palette.TEXT_DIM), (sx + 16, ly))
            ly += 18

        # ── Hint bar ──────────────────────────────────────────────────
        hint = "Space: play/pause   .: step   T: theory   V: vaccinate mode"
        h_surf = font_sm.render(hint, True, Palette.TEXT_DIM)
        self.screen.blit(
            h_surf,
            (self.screen.get_width() // 2 - h_surf.get_width() // 2,
             self.screen.get_height() - 20),
        )

        # ── Vaccinate mode indicator ──────────────────────────────────
        if self._vaccinate_mode:
            ind = font_sm.render("[ VACCINATE MODE ON ]", True, (25, 220, 140))
            self.screen.blit(ind, (sx, self.sidebar_rect.bottom - 88))

    def _draw_sir_chart(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        """Draw the S/I/R population dynamics mini-chart."""
        # Background
        pygame.draw.rect(surface, (20, 25, 32), rect)
        pygame.draw.rect(surface, Palette.PANEL_BORDER, rect, 1)

        # Label
        fonts = self.renderer.get_fonts()
        label = fonts["sm"].render("Population Dynamics", True, Palette.TEXT_DIM)
        surface.blit(label, (rect.x + 4, rect.y + 3))

        history = list(self._sir_history)
        n = len(history)
        if n < 2:
            msg = fonts["sm"].render("Start simulation to see chart", True, Palette.TEXT_DIM)
            surface.blit(msg, msg.get_rect(center=rect.center))
            return

        # Chart area (leave 18px at top for label)
        chart_rect = pygame.Rect(rect.x + 1, rect.y + 18, rect.width - 2, rect.height - 19)

        # Draw one polyline per state
        for state_idx, color in [(0, COLOR_S), (1, COLOR_I), (2, COLOR_R)]:
            points = []
            for i, fracs in enumerate(history):
                px = chart_rect.x + int(i * (chart_rect.width - 1) / max(1, n - 1))
                py = chart_rect.bottom - int(fracs[state_idx] * chart_rect.height)
                py = max(chart_rect.top, min(chart_rect.bottom, py))
                points.append((px, py))
            if len(points) >= 2:
                pygame.draw.lines(surface, color, False, points, 1)

    def _draw_theory_overlay(self) -> None:
        """
        Draw a semi-transparent theory panel over the grid area.

        Covers the grid_rect with alpha=200 dark overlay, then renders
        the SIR theoretical background in readable text.
        """
        fonts  = self.renderer.get_fonts()
        font_md = fonts["md"]
        font_sm = fonts["sm"]

        # Semi-transparent dark overlay
        overlay = pygame.Surface(
            (self.grid_rect.width, self.grid_rect.height), pygame.SRCALPHA
        )
        overlay.fill((10, 12, 18, 210))
        self.screen.blit(overlay, self.grid_rect.topleft)

        theory_lines = [
            ("SIR Stochastic CA — Theory", font_md, Palette.TEXT_ACCENT),
            ("", font_sm, Palette.TEXT_DIM),
            ("STOCHASTIC CELLULAR AUTOMATON", font_sm, Palette.TEXT_ACCENT),
            ("Unlike Conway's Life (deterministic), each cell's next", font_sm, Palette.TEXT),
            ("state is drawn from a probability distribution. Same", font_sm, Palette.TEXT),
            ("neighbourhood → different outcomes every run.", font_sm, Palette.TEXT),
            ("", font_sm, Palette.TEXT_DIM),
            ("MONTE CARLO METHOD", font_sm, Palette.TEXT_ACCENT),
            ("We independently sample Bernoulli(p) for every cell", font_sm, Palette.TEXT),
            ("each generation. For large grids, aggregate S/I/R", font_sm, Palette.TEXT),
            ("fractions converge to the mean-field ODE solution:", font_sm, Palette.TEXT),
            ("  dS/dt = -β·S·I/N", font_sm, Palette.CELL_BORN),
            ("  dI/dt =  β·S·I/N - γ·I", font_sm, Palette.CELL_BORN),
            ("  dR/dt =  γ·I", font_sm, Palette.CELL_BORN),
            ("", font_sm, Palette.TEXT_DIM),
            ("INFECTION MODEL  P(S→I) = 1 - (1-β)^k", font_sm, Palette.TEXT_ACCENT),
            ("k = infected Moore neighbours. Each neighbour makes", font_sm, Palette.TEXT),
            ("an independent transmission attempt (binomial model).", font_sm, Palette.TEXT),
            ("", font_sm, Palette.TEXT_DIM),
            ("RECOVERY  P(I→R) = γ per generation", font_sm, Palette.TEXT_ACCENT),
            ("Recovery time follows Geometric(γ) — memoryless.", font_sm, Palette.TEXT),
            ("Mean infectious period = 1/γ generations.", font_sm, Palette.TEXT),
            ("", font_sm, Palette.TEXT_DIM),
            ("R₀ = β·(1/γ)·8  (max 8 Moore neighbours)", font_sm, Palette.TEXT_ACCENT),
            ("R₀ > 1 → epidemic grows.  R₀ < 1 → fades out.", font_sm, Palette.TEXT),
            ("", font_sm, Palette.TEXT_DIM),
            ("[Click Theory button or press T to close]", font_sm, Palette.TEXT_DIM),
        ]

        tx = self.grid_rect.x + 20
        ty = self.grid_rect.y + 20
        line_h = 18

        for text, font, color in theory_lines:
            if text:
                surf = font.render(text, True, color)
                self.screen.blit(surf, (tx, ty))
            ty += line_h

    def _draw_banner(self, text: str, color: tuple) -> None:
        fonts = self.renderer.get_fonts()
        surf  = fonts["md"].render(text, True, color)
        bx    = self.grid_rect.x + 10
        by    = self.grid_rect.bottom - 36
        bg    = pygame.Surface((surf.get_width() + 20, 28), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 180))
        self.screen.blit(bg,   (bx - 4, by - 2))
        self.screen.blit(surf, (bx + 6, by + 2))

    # ═══════════════════════════════════ SIR callbacks ═══════════════
    def _switch_to_sir(self) -> None:
        """Enter SIR epidemic mode."""
        self.running = False
        self.mode    = "sir"
        if self.sir_grid is None:
            self.sir_grid = SIRGrid(
                GRID_COLS, GRID_ROWS,
                self.slider_infection.value,
                self.slider_recovery.value,
            )
            self.sir_grid.seed_infection(density=0.02)
            self._sir_history.clear()
            self._sir_history.append(self.sir_grid.fractions)
        # Sync play button state
        self.btn_sir_play.active = False
        self.btn_sir_play.label  = "Play"

    def _switch_to_gol(self) -> None:
        """Return to Conway's Game of Life mode."""
        self.running          = False
        self.mode             = "gol"
        self._vaccinate_mode  = False
        self._theory_visible  = False
        self.btn_vaccinate.active = False
        self.btn_theory.active    = False
        self.btn_play.active = False
        self.btn_play.label  = "Play"

    def _toggle_sir_play(self) -> None:
        self.running = not self.running
        self.btn_sir_play.label  = "Pause" if self.running else "Play"
        self.btn_sir_play.active = self.running
        self._accum = 0.0

    def _do_sir_step(self) -> None:
        if self.sir_grid:
            self.sir_grid.step()
            self._sir_history.append(self.sir_grid.fractions)

    def _sir_reset(self) -> None:
        if self.sir_grid:
            self.sir_grid.reset()
        self._sir_history.clear()
        self.running = False
        self.btn_sir_play.active = False
        self.btn_sir_play.label  = "Play"

    def _sir_seed(self) -> None:
        if self.sir_grid:
            self.sir_grid.seed_infection(density=0.03)
            self._sir_history.append(self.sir_grid.fractions)

    def _toggle_vaccinate(self) -> None:
        self._vaccinate_mode      = not self._vaccinate_mode
        self.btn_vaccinate.active = self._vaccinate_mode

    def _toggle_theory(self) -> None:
        self._theory_visible  = not self._theory_visible
        self.btn_theory.active = self._theory_visible

    # ═══════════════════════════════════ callbacks ═══════════════════
    def _toggle_play(self) -> None:
        self.running = not self.running
        self.btn_play.label  = "Pause" if self.running else "Play"
        self.btn_play.active = self.running
        self._accum = 0.0

    def _do_step(self) -> None:
        self.grid.step()

    def _reset(self) -> None:
        self.running = False
        self.btn_play.active = False
        self.btn_play.label  = "Play"
        self.grid.clear()
        self.easter.dismiss()

    def _clear(self) -> None:
        self.grid.clear()
        self.easter.dismiss()

    def _randomize(self) -> None:
        self.grid.randomize(density=0.32)
        self.easter.dismiss()

    def _toggle_toroidal(self) -> None:
        self.grid.toroidal = not self.grid.toroidal
        self.btn_toroidal.active = self.grid.toroidal
        label = "Toroidal" if self.grid.toroidal else "Finite"
        self._status(label + " boundary")

    def _toggle_gridlines(self) -> None:
        self.renderer.show_grid_lines = not self.renderer.show_grid_lines
        self.btn_gridlines.active     = self.renderer.show_grid_lines

    def _cycle_colour_mode(self) -> None:
        modes = Renderer.COLOUR_MODES
        idx   = modes.index(self.renderer.colour_mode)
        self.renderer.colour_mode = modes[(idx + 1) % len(modes)]
        self._status("Colour: " + self.renderer.colour_mode)

    # ── topology switch ───────────────────────────────────────────────
    def _toggle_topology(self) -> None:
        """
        Switch between square and hex topology, preserving the cell state.

        When switching:
          1. Save current cells and generation.
          2. Instantiate a new grid of the target type.
          3. Copy state — the numpy array shape is the same (rows×cols).
          4. Re-parse the current rule; if invalid for the new topology
             (e.g. B3/S23 has max 8, valid on hex since 3 <= 6) we fall
             back to the topology's default rule.
          5. Tell the renderer to switch drawing mode.
          6. Update the rule dropdown options.
        """
        saved_cells = self.grid.get_state()
        saved_gen   = self.grid.generation
        saved_toro  = self.grid.toroidal
        old_rule    = self.grid.rule_string

        new_topo = "hex" if self.topology == "square" else "square"
        self.topology = new_topo

        # Create new grid
        self.grid = make_grid(new_topo, GRID_COLS, GRID_ROWS)
        self.grid.set_state(saved_cells)
        self.grid.generation = saved_gen
        self.grid.toroidal   = saved_toro

        # Try to keep current rule; fall back to topology default
        if not self.grid.parse_rule(old_rule):
            self.grid.parse_rule(self.grid.DEFAULT_RULE)

        # Update renderer topology and recalc hex geometry
        self.renderer.set_topology(new_topo)

        # Swap the rule dropdown options
        if new_topo == "hex":
            self.dropdown_rule.options        = list(HEX_RULES.keys())
            self.dropdown_rule.selected_index = 0
            self._apply_rule(HEX_RULES[self.dropdown_rule.selected][0])
        else:
            self.dropdown_rule.options        = list(SQUARE_RULES.keys())
            self.dropdown_rule.selected_index = 0
            self._apply_rule(SQUARE_RULES[self.dropdown_rule.selected][0])

        self.btn_topology.active = (new_topo == "hex")
        self.btn_topology.label  = "Square" if new_topo == "hex" else "Hex Mode"
        self._status("Topology: " + self.grid.topology_name)

    # ── patterns ──────────────────────────────────────────────────────
    def _arm_pattern_insert(self) -> None:
        self._insert_armed = True
        self._status("Click on the grid to insert pattern")

    def _insert_pattern(self, col: int, row: int) -> None:
        name = self.dropdown_pattern.selected
        pat  = PATTERNS.get(name)
        if pat is None:
            return
        ph = len(pat.grid)
        pw = len(pat.grid[0]) if ph > 0 else 0
        c0 = max(0, col - pw // 2)
        r0 = max(0, row - ph // 2)
        self.grid.place_pattern(pat.grid, c0, r0)
        self._status(f"Inserted: {name}")

    # ── rules ─────────────────────────────────────────────────────────
    def _apply_rule(self, rule_str: str) -> None:
        ok = self.grid.parse_rule(rule_str)
        if not ok:
            self._status("Invalid rule for this topology")
        else:
            self._status(f"Rule: {rule_str}")

    # ── save / load ───────────────────────────────────────────────────
    def _save_state(self) -> None:
        data = {
            "cells":      self.grid.get_state(),
            "generation": self.grid.generation,
            "rule":       self.grid.rule_string,
            "toroidal":   self.grid.toroidal,
            "topology":   self.topology,
        }
        try:
            with open(SAVE_FILE, "wb") as f:
                pickle.dump(data, f)
            self._status(f"Saved to {SAVE_FILE}")
        except OSError as e:
            self._status(f"Save failed: {e}")

    def _load_state(self) -> None:
        if not os.path.exists(SAVE_FILE):
            self._status("No save file found")
            return
        try:
            with open(SAVE_FILE, "rb") as f:
                data = pickle.load(f)
            topo = data.get("topology", "square")
            if topo != self.topology:
                self._toggle_topology()   # switch topology to match save
            self.grid.set_state(data["cells"])
            self.grid.generation = data.get("generation", 0)
            self.grid.toroidal   = data.get("toroidal",  True)
            self.grid.parse_rule(data.get("rule", self.grid.DEFAULT_RULE))
            self.btn_toroidal.active = self.grid.toroidal
            self._status("State loaded")
        except Exception as e:
            self._status(f"Load failed: {e}")

    def _draw_easter_egg_overlay(self) -> None:
        """Draw the full grayscale portrait over the grid, then the HUD."""
        self.easter.draw_portrait_on_grid(self.screen, self.grid_rect)
        self.easter.draw_overlay(self.screen, self.grid_rect)

    def _status(self, msg: str) -> None:
        self._status_message = msg
        self._status_timer   = 120   # ~2 s at 60 FPS

    # ── resize ────────────────────────────────────────────────────────
    def _on_resize(self, w: int, h: int) -> None:
        old_sx = self.sidebar_rect.x
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        self._compute_rects(w, h)
        self.renderer.update_rect(self.grid_rect, self.sidebar_rect, self.screen)
        # Shift every widget rect by however far the sidebar moved
        dx = self.sidebar_rect.x - old_sx
        if dx:
            for widget in self._all_widgets:
                widget.rect.x += dx
            for widget in self._sir_widgets:
                widget.rect.x += dx
            if hasattr(self, "_sir_chart_rect"):
                self._sir_chart_rect.x += dx

    # ── expose grid_rect for banner drawing ───────────────────────────
    @property
    def grid_rect(self) -> pygame.Rect:
        return self._grid_rect

    @grid_rect.setter
    def grid_rect(self, r: pygame.Rect) -> None:
        self._grid_rect = r

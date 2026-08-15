"""
ui_components.py – Reusable pygame UI widgets.

Provides Button, ToggleButton, Slider, and DropdownMenu with hover/press
animations, smooth rendering, and a consistent dark-mode colour palette.
"""

import pygame
from typing import Callable, Optional


# ══════════════════════════════════════════ colour palette ══════════
class Palette:
    BG          = (13,  17,  23)    # window background
    PANEL       = (22,  27,  34)    # sidebar / panel
    PANEL_BORDER= (48,  54,  61)    # panel edge
    CELL_DEAD   = (20,  25,  32)    # grid background
    CELL_ALIVE  = (56, 189, 248)    # alive  — sky blue
    CELL_BORN   = (52, 211, 153)    # just born — mint green
    CELL_DYING  = (248, 113, 113)   # about to die — soft red
    GRID_LINE   = (30,  37,  46)    # subtle grid lines

    BTN_NORMAL  = (30,  38,  50)
    BTN_HOVER   = (40,  52,  72)
    BTN_ACTIVE  = (56, 139, 253)    # accent blue
    BTN_DANGER  = (185, 28,  28)    # red for destructive actions
    BTN_DANGER_H= (220, 38,  38)
    BTN_SUCCESS = (22, 163, 74)
    BTN_SUCCESS_H=(34, 197, 94)

    TEXT        = (229, 233, 240)
    TEXT_DIM    = (110, 118, 129)
    TEXT_ACCENT = (56, 189, 248)
    ACCENT      = (56, 139, 253)

    SLIDER_TRACK= (40,  48,  60)
    SLIDER_FILL = (56, 139, 253)
    SLIDER_THUMB= (229, 233, 240)

    HIGHLIGHT   = (56, 139, 253)
    SEPARATOR   = (33,  38,  45)


# ══════════════════════════════════════════════════════ Button ══════
class Button:
    """Rectangular button with hover/press colour transitions."""

    def __init__(
        self,
        rect: tuple[int, int, int, int],
        label: str,
        color_normal:  tuple = Palette.BTN_NORMAL,
        color_hover:   tuple = Palette.BTN_HOVER,
        color_active:  tuple = Palette.BTN_ACTIVE,
        font:          Optional[pygame.font.Font] = None,
        text_color:    tuple = Palette.TEXT,
        corner_radius: int   = 8,
        callback:      Optional[Callable] = None,
        tooltip:       str   = "",
    ):
        self.rect           = pygame.Rect(rect)
        self.label          = label
        self.color_normal   = color_normal
        self.color_hover    = color_hover
        self.color_active   = color_active
        self.font           = font
        self.text_color     = text_color
        self.corner_radius  = corner_radius
        self.callback       = callback
        self.tooltip        = tooltip

        self._hovered  = False
        self._pressed  = False
        self._flash    = 0          # frames to show "active" flash

    # ── state ────────────────────────────────────────────────────────
    def update(self, mouse_pos: tuple[int, int]) -> None:
        self._hovered = self.rect.collidepoint(mouse_pos)
        if self._flash > 0:
            self._flash -= 1

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Returns True if the button was clicked."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self._pressed = True
                return False
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self._pressed and self.rect.collidepoint(event.pos):
                self._pressed = False
                self._flash   = 4
                if self.callback:
                    self.callback()
                return True
            self._pressed = False
        return False

    # ── drawing ──────────────────────────────────────────────────────
    def draw(self, surface: pygame.Surface) -> None:
        if self._flash > 0 or self._pressed:
            color = self.color_active
        elif self._hovered:
            color = self.color_hover
        else:
            color = self.color_normal

        pygame.draw.rect(surface, color, self.rect, border_radius=self.corner_radius)

        # Subtle border
        border_color = Palette.ACCENT if (self._hovered or self._flash) else Palette.PANEL_BORDER
        pygame.draw.rect(surface, border_color, self.rect, width=1, border_radius=self.corner_radius)

        if self.font:
            text_surf = self.font.render(self.label, True, self.text_color)
            text_rect = text_surf.get_rect(center=self.rect.center)
            surface.blit(text_surf, text_rect)

    def flash(self) -> None:
        """Briefly highlight the button (e.g. keyboard shortcut triggered)."""
        self._flash = 6


# ══════════════════════════════════════════════ ToggleButton ════════
class ToggleButton(Button):
    """Button that stays highlighted while active."""

    def __init__(self, *args, active: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.active = active

    def handle_event(self, event: pygame.event.Event) -> bool:
        clicked = super().handle_event(event)
        if clicked:
            self.active = not self.active
        return clicked

    def draw(self, surface: pygame.Surface) -> None:
        if self.active:
            # Draw with accent fill when toggled on
            pygame.draw.rect(surface, self.color_active, self.rect, border_radius=self.corner_radius)
            pygame.draw.rect(surface, Palette.ACCENT, self.rect, width=1, border_radius=self.corner_radius)
            if self.font:
                text_surf = self.font.render(self.label, True, (255, 255, 255))
                surface.blit(text_surf, text_surf.get_rect(center=self.rect.center))
        else:
            super().draw(surface)


# ════════════════════════════════════════════════════ Slider ════════
class Slider:
    """Horizontal slider returning a float in [min_val, max_val]."""

    def __init__(
        self,
        rect: tuple[int, int, int, int],
        min_val: float,
        max_val: float,
        value:   float,
        label:   str  = "",
        font:    Optional[pygame.font.Font] = None,
        fmt:     str  = "{:.1f}",
        integer: bool = False,
    ):
        self.rect    = pygame.Rect(rect)
        self.min_val = min_val
        self.max_val = max_val
        self._value  = float(value)
        self.label   = label
        self.font    = font
        self.fmt     = fmt
        self.integer = integer
        self._dragging = False

    # ── value access ─────────────────────────────────────────────────
    @property
    def value(self) -> float:
        return round(self._value) if self.integer else self._value

    @value.setter
    def value(self, v: float) -> None:
        self._value = max(self.min_val, min(self.max_val, float(v)))

    # ── events ───────────────────────────────────────────────────────
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Returns True if the value changed."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # The thumb is 12px wide and extends 4px above/below the 8px track.
            # Inflate the hit rect to cover the full thumb at either extreme so
            # clicks on a maxed-out or zeroed-out thumb are never missed.
            hit = self.rect.inflate(12, 8)
            if hit.collidepoint(event.pos):
                self._dragging = True
                self._set_from_x(event.pos[0])
                return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
        if event.type == pygame.MOUSEMOTION and self._dragging:
            self._set_from_x(event.pos[0])
            return True
        return False

    def _set_from_x(self, x: int) -> None:
        t = (x - self.rect.x) / max(1, self.rect.width)
        t = max(0.0, min(1.0, t))
        self._value = self.min_val + t * (self.max_val - self.min_val)

    # ── drawing ──────────────────────────────────────────────────────
    def draw(self, surface: pygame.Surface) -> None:
        track = self.rect
        pygame.draw.rect(surface, Palette.SLIDER_TRACK, track, border_radius=4)

        t = (self._value - self.min_val) / max(1e-9, self.max_val - self.min_val)
        fill_w = max(8, int(t * track.width))
        fill_rect = pygame.Rect(track.x, track.y, fill_w, track.height)
        pygame.draw.rect(surface, Palette.SLIDER_FILL, fill_rect, border_radius=4)

        # Thumb
        thumb_x = track.x + int(t * track.width)
        thumb_rect = pygame.Rect(thumb_x - 6, track.y - 4, 12, track.height + 8)
        pygame.draw.rect(surface, Palette.SLIDER_THUMB, thumb_rect, border_radius=4)

        if self.font and self.label:
            val_str  = self.fmt.format(self.value)
            text_str = f"{self.label}: {val_str}"
            surf     = self.font.render(text_str, True, Palette.TEXT)
            surface.blit(surf, (track.x, track.y - 20))


# ════════════════════════════════════════════════ Dropdown ══════════
class DropdownMenu:
    """
    Scrollable single-select dropdown with a side scrollbar.

    - Shows at most MAX_VISIBLE items.
    - Scroll via mousewheel OR by clicking / dragging the scrollbar on the right.
    - Opens upward when there is not enough space below the header.
    - Closes when clicking anywhere outside the list.
    """

    ITEM_H      = 28
    MAX_VISIBLE = 6
    _SB_W       = 10    # scrollbar width in pixels

    def __init__(
        self,
        rect:    tuple[int, int, int, int],
        options: list[str],
        font:    Optional[pygame.font.Font] = None,
        label:   str = "",
    ):
        self.rect    = pygame.Rect(rect)
        self.options = options
        self.font    = font
        self.label   = label
        self.selected_index = 0
        self._open        = False
        self._scroll      = 0
        self._hovered_idx: Optional[int] = None
        self._opens_up    = False

        # Scrollbar drag state
        self._sb_dragging       = False
        self._sb_drag_start_y   = 0
        self._sb_drag_start_scr = 0

    @property
    def selected(self) -> str:
        return self.options[self.selected_index]

    # ── geometry ──────────────────────────────────────────────────────
    def _needs_scrollbar(self) -> bool:
        return len(self.options) > self.MAX_VISIBLE

    def _visible_count(self) -> int:
        return min(self.MAX_VISIBLE, len(self.options))

    def _panel_height(self) -> int:
        return self._visible_count() * self.ITEM_H

    def _panel_top(self) -> int:
        if self._opens_up:
            return self.rect.top - self._panel_height()
        return self.rect.bottom

    def _panel_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x, self._panel_top(),
                           self.rect.width, self._panel_height())

    def _item_area_width(self) -> int:
        """Item text area — narrowed when scrollbar is present."""
        return self.rect.width - (self._SB_W + 3 if self._needs_scrollbar() else 0)

    def _visible_option_rects(self) -> list[tuple[int, pygame.Rect]]:
        """(abs_index, rect) for each visible row — width = item area only."""
        top = self._panel_top()
        iw  = self._item_area_width()
        return [
            (abs_idx, pygame.Rect(self.rect.x, top + slot * self.ITEM_H, iw, self.ITEM_H))
            for slot, abs_idx in enumerate(
                range(self._scroll, self._scroll + self._visible_count())
            )
        ]

    # ── scrollbar geometry ────────────────────────────────────────────
    def _sb_track_rect(self) -> pygame.Rect:
        panel = self._panel_rect()
        return pygame.Rect(
            panel.right - self._SB_W - 1,
            panel.top   + 2,
            self._SB_W,
            panel.height - 4,
        )

    def _sb_thumb_rect(self) -> pygame.Rect:
        track  = self._sb_track_rect()
        n      = len(self.options)
        th_h   = max(16, int(track.height * self.MAX_VISIBLE / n))
        max_s  = max(1, n - self.MAX_VISIBLE)
        th_y   = track.top + int((self._scroll / max_s) * (track.height - th_h))
        return pygame.Rect(track.x, th_y, track.width, th_h)

    def _scroll_to_y(self, y: int) -> None:
        """Set scroll so the thumb centre is at y within the track."""
        track = self._sb_track_rect()
        n     = len(self.options)
        th_h  = max(16, int(track.height * self.MAX_VISIBLE / n))
        max_s = n - self.MAX_VISIBLE
        rel   = y - track.top - th_h // 2
        ratio = rel / max(1, track.height - th_h)
        self._scroll = max(0, min(max_s, int(ratio * max_s)))

    # ── events ────────────────────────────────────────────────────────
    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Returns the newly selected option string, or None."""

        # MOUSEBUTTONUP — end scrollbar drag
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._sb_dragging = False

        # MOUSEMOTION — scrollbar drag takes priority over hover
        if event.type == pygame.MOUSEMOTION:
            if self._sb_dragging and self._open:
                track = self._sb_track_rect()
                n     = len(self.options)
                th_h  = max(16, int(track.height * self.MAX_VISIBLE / n))
                max_s = n - self.MAX_VISIBLE
                dy    = event.pos[1] - self._sb_drag_start_y
                ratio = dy / max(1, track.height - th_h)
                self._scroll = max(0, min(max_s,
                    self._sb_drag_start_scr + int(ratio * max_s)))
                return None
            if self._open:
                self._hovered_idx = None
                sb_left = self._sb_track_rect().left if self._needs_scrollbar() else 10**9
                for abs_idx, r in self._visible_option_rects():
                    if r.collidepoint(event.pos) and event.pos[0] < sb_left:
                        self._hovered_idx = abs_idx
            return None

        # MOUSEWHEEL — scroll list
        if event.type == pygame.MOUSEWHEEL and self._open:
            max_s = max(0, len(self.options) - self.MAX_VISIBLE)
            self._scroll = max(0, min(max_s, self._scroll - event.y))
            return None

        # MOUSEBUTTONDOWN — scrollbar, header, item, or outside
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            # Scrollbar interaction (checked before item/close logic)
            if self._open and self._needs_scrollbar():
                track = self._sb_track_rect()
                if track.collidepoint(event.pos):
                    thumb = self._sb_thumb_rect()
                    if thumb.collidepoint(event.pos):
                        # Begin dragging thumb
                        self._sb_dragging       = True
                        self._sb_drag_start_y   = event.pos[1]
                        self._sb_drag_start_scr = self._scroll
                    else:
                        # Click on track → jump to that position
                        self._scroll_to_y(event.pos[1])
                    return None   # consumed — keep dropdown open

            # Toggle open/closed via header
            if self.rect.collidepoint(event.pos):
                self._open        = not self._open
                self._sb_dragging = False
                return None

            # Select an item
            if self._open:
                for abs_idx, r in self._visible_option_rects():
                    if r.collidepoint(event.pos):
                        self.selected_index = abs_idx
                        self._open          = False
                        self._sb_dragging   = False
                        return self.options[abs_idx]
                # Click outside → close
                self._open = False

        return None

    def close(self) -> None:
        self._open        = False
        self._sb_dragging = False

    # ── drawing ───────────────────────────────────────────────────────
    def draw(self, surface: pygame.Surface,
             screen_bottom: Optional[int] = None) -> None:
        if screen_bottom is not None:
            space_below    = screen_bottom - self.rect.bottom
            self._opens_up = space_below < self._panel_height() + 10
        else:
            self._opens_up = False

        # Header button
        hdr_color = Palette.BTN_HOVER if self._open else Palette.BTN_NORMAL
        pygame.draw.rect(surface, hdr_color, self.rect, border_radius=6)
        pygame.draw.rect(surface, Palette.ACCENT, self.rect, width=1, border_radius=6)
        if self.font:
            surf = self.font.render(self.selected, True, Palette.TEXT)
            surface.blit(surf, surf.get_rect(midleft=(self.rect.x + 10, self.rect.centery)))
            arrow = "▲" if (self._open and not self._opens_up) or \
                           (not self._open and self._opens_up) else "▼"
            a_surf = self.font.render(arrow, True, Palette.TEXT_DIM)
            surface.blit(a_surf, a_surf.get_rect(midright=(self.rect.right - 8, self.rect.centery)))

        if not self._open:
            return

        # Panel background
        panel = self._panel_rect()
        pygame.draw.rect(surface, Palette.PANEL, panel)
        pygame.draw.rect(surface, Palette.ACCENT, panel, width=1)

        # Visible items
        for abs_idx, r in self._visible_option_rects():
            if abs_idx >= len(self.options):
                break
            bg = (Palette.BTN_HOVER  if abs_idx == self._hovered_idx  else
                  Palette.BTN_ACTIVE if abs_idx == self.selected_index else
                  Palette.PANEL)
            pygame.draw.rect(surface, bg, r)
            if self.font:
                s = self.font.render(self.options[abs_idx], True, Palette.TEXT)
                surface.blit(s, s.get_rect(midleft=(r.x + 10, r.centery)))

        # Scrollbar (only when list is longer than MAX_VISIBLE)
        if self._needs_scrollbar():
            track = self._sb_track_rect()
            thumb = self._sb_thumb_rect()
            pygame.draw.rect(surface, Palette.SLIDER_TRACK, track, border_radius=4)
            pygame.draw.rect(surface, Palette.SLIDER_FILL,  thumb, border_radius=4)


# ════════════════════════════════════════════════ helpers ════════════
def draw_separator(surface: pygame.Surface, x: int, y: int, w: int) -> None:
    pygame.draw.line(surface, Palette.SEPARATOR, (x, y), (x + w, y))


def draw_label(
    surface: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    pos: tuple[int, int],
    color: tuple = Palette.TEXT_DIM,
    anchor: str = "topleft",
) -> pygame.Rect:
    surf = font.render(text, True, color)
    rect = surf.get_rect(**{anchor: pos})
    surface.blit(surf, rect)
    return rect


def draw_value_row(
    surface: pygame.Surface,
    font: pygame.font.Font,
    label: str,
    value: str,
    x: int,
    y: int,
    width: int,
    label_color: tuple = Palette.TEXT_DIM,
    value_color: tuple = Palette.TEXT_ACCENT,
) -> None:
    draw_label(surface, font, label, (x, y), label_color)
    draw_label(surface, font, value, (x + width, y), value_color, anchor="topright")

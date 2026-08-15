"""
easter_egg.py – Secret grayscale-portrait easter egg.

Trigger: type  L → I → F → E  in sequence (within 2 s each).

What happens:
  • The grid is replaced by a full-colour grayscale portrait of one of
    three people, rendered cell-by-cell with a warm sepia colour ramp.
  • Single click on the grid  → next portrait
  • Double click on the grid  → skip one portrait
  • Esc                       → dismiss, grid returns to CA mode

The CA state is completely untouched.  The portrait is a visual overlay
drawn on top of the grid area; it is removed on dismiss.
"""

import os
import threading
import numpy as np
import pygame

from image_utils import image_to_gray

# ── photo manifest ───────────────────────────────────────────────────────────
_PHOTO_DIR = os.path.join(os.path.dirname(__file__), "..", "Photos")
_IMG_EXTS  = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".gif")


def _find_photo(stem: str) -> str:
    """Return the path for the first file matching <stem>.<any image ext>."""
    for ext in _IMG_EXTS:
        for candidate in (ext, ext.upper()):
            p = os.path.join(_PHOTO_DIR, stem + candidate)
            if os.path.exists(p):
                return p
    # Fallback — original name (will surface a clear FileNotFoundError if missing)
    return os.path.join(_PHOTO_DIR, stem + ".PNG")


_PORTRAITS = [
    {"path": _find_photo("easter_1"), "contrast": 1.5, "sharpen": 1.3},
    {"path": _find_photo("easter_2"), "contrast": 1.5, "sharpen": 1.3},
    {"path": _find_photo("easter_3"), "contrast": 1.6, "sharpen": 1.4},
]

# Secret key sequence
_CODE         = [pygame.K_l, pygame.K_i, pygame.K_f, pygame.K_e]
_CODE_TIMEOUT = 2.0

# Double-click window (ms)
_DCLICK_MS = 350

# ── sepia colour ramp ────────────────────────────────────────────────────────
# Maps brightness [0, 1] → RGB through three anchor colours:
#   0.0  deep shadow  (near-black warm)
#   0.5  midtone      (warm amber skin-tone)
#   1.0  highlight    (warm cream)
_C_DARK  = np.array([12,   8,   5], dtype=np.float32)
_C_MID   = np.array([155, 110,  65], dtype=np.float32)
_C_LIGHT = np.array([242, 218, 185], dtype=np.float32)


def _gray_to_rgb(gray: np.ndarray) -> np.ndarray:
    """
    Vectorised sepia ramp.  gray: float32 (rows, cols) in [0,1].
    Returns uint8 (rows, cols, 3).
    """
    t   = gray[:, :, np.newaxis]          # (rows, cols, 1)
    t2  = np.clip(t * 2.0, 0.0, 1.0)     # lo half:  0→1 maps 0.0→0.5
    t2h = np.clip((t - 0.5) * 2.0, 0.0, 1.0)  # hi half: 0→1 maps 0.5→1.0

    lo  = _C_DARK  + t2  * (_C_MID   - _C_DARK)
    hi  = _C_MID   + t2h * (_C_LIGHT - _C_MID)
    rgb = np.where(t < 0.5, lo, hi)
    return np.clip(rgb, 0, 255).astype(np.uint8)


class EasterEgg:
    """Manages the easter egg state machine and portrait rendering."""

    def __init__(self, grid_cols: int, grid_rows: int):
        self.cols = grid_cols
        self.rows = grid_rows

        self._state         = "idle"   # "idle" | "active"
        self._seq_pos       = 0
        self._last_key_time = 0.0
        self._portrait_idx  = 0

        # Gray arrays: float32 (rows, cols) per portrait, loaded in background
        self._gray_cache: dict[int, np.ndarray]      = {}
        # Pygame Surfaces baked from gray arrays (created lazily after pygame init)
        self._surf_cache: dict[int, pygame.Surface]  = {}
        self._cache_lock = threading.Lock()

        # Double-click tracking (pygame ticks)
        self._last_click_ms = 0

        # Overlay animation
        self._banner_timer = 0    # frames remaining for unlock banner
        self._flash_frames = 0   # frames for portrait-switch flash

        # Fonts — set on first draw() call
        self._font_xl = None
        self._font_md = None

        # Kick off background pre-load
        self._preload_thread = threading.Thread(target=self._preload_all, daemon=True)
        self._preload_thread.start()

    # ── background pre-loading ──────────────────────────────────────────────
    def _preload_all(self) -> None:
        for idx, p in enumerate(_PORTRAITS):
            gray = image_to_gray(
                p["path"], self.cols, self.rows,
                contrast=p["contrast"], sharpen=p["sharpen"],
            )
            with self._cache_lock:
                self._gray_cache[idx] = gray

    @property
    def ready(self) -> bool:
        with self._cache_lock:
            return len(self._gray_cache) == len(_PORTRAITS)

    # ── surface baking (called on the pygame thread after display is up) ────
    def _get_surface(self, idx: int) -> "pygame.Surface | None":
        if idx in self._surf_cache:
            return self._surf_cache[idx]
        with self._cache_lock:
            gray = self._gray_cache.get(idx)
        if gray is None:
            return None   # not loaded yet
        rgb  = _gray_to_rgb(gray)              # (rows, cols, 3)
        surf = pygame.surfarray.make_surface(  # needs (cols, rows, 3)
            rgb.transpose(1, 0, 2)
        )
        self._surf_cache[idx] = surf
        return surf

    # ── public API ──────────────────────────────────────────────────────────
    @property
    def is_active(self) -> bool:
        return self._state == "active"

    def handle_keydown(self, event: pygame.event.Event) -> "str | None":
        """
        Returns "triggered", "dismiss", or None.
        Arrow-key / portrait navigation is now handled by handle_grid_click().
        """
        now = float(pygame.time.get_ticks()) / 1000.0
        k   = event.key

        if k == pygame.K_ESCAPE and self._state == "active":
            self._reset()
            return "dismiss"

        if self._state == "idle":
            if now - self._last_key_time > _CODE_TIMEOUT:
                self._seq_pos = 0
            if k == _CODE[self._seq_pos]:
                self._seq_pos      += 1
                self._last_key_time = now
                if self._seq_pos == len(_CODE):
                    self._seq_pos      = 0
                    self._state        = "active"
                    self._banner_timer = 180
                    return "triggered"
            else:
                self._seq_pos      = 1 if k == _CODE[0] else 0
                self._last_key_time = now

        return None

    def handle_grid_click(self, forward: bool = True) -> bool:
        """
        Called when user clicks on the grid while the easter egg is active.

        forward=True  (right half of grid) → next portrait (+1)
        forward=False (left  half of grid) → previous portrait (-1)

        Returns True so the caller knows the portrait changed.
        """
        if not self.is_active:
            return False
        step = 1 if forward else -1
        self._portrait_idx = (self._portrait_idx + step) % len(_PORTRAITS)
        self._flash_frames  = 18
        return True

    def update(self) -> None:
        if self._banner_timer > 0:
            self._banner_timer -= 1
        if self._flash_frames > 0:
            self._flash_frames -= 1

    def dismiss(self) -> None:
        self._reset()

    # ── drawing ─────────────────────────────────────────────────────────────
    def draw_portrait_on_grid(
        self,
        surface:   pygame.Surface,
        grid_rect: pygame.Rect,
    ) -> None:
        """
        Draw the current portrait as a full grayscale-coloured overlay that
        covers the entire grid area.  Called from game._render() when active.
        This is the ONLY easter egg rendering that touches the grid surface —
        the CA renderer underneath is irrelevant while this is up.
        """
        if not self.is_active:
            return

        self._ensure_fonts()

        surf = self._get_surface(self._portrait_idx)
        if surf is None:
            # Portrait still loading — show a spinner message
            msg  = self._font_md.render("Loading portrait...", True, (56, 189, 248))
            surface.fill((13, 17, 23), grid_rect)
            surface.blit(msg, msg.get_rect(center=grid_rect.center))
            return

        # Scale to full grid area with smooth interpolation
        scaled = pygame.transform.smoothscale(surf, (grid_rect.width, grid_rect.height))
        surface.blit(scaled, grid_rect.topleft)

        # Subtle cell-grid lines on top (thin, semi-transparent)
        self._draw_grid_lines(surface, grid_rect)

        # Portrait-switch colour flash
        if self._flash_frames > 0:
            t     = self._flash_frames / 18
            alpha = int(t * 80)
            flash = pygame.Surface((grid_rect.width, grid_rect.height), pygame.SRCALPHA)
            flash.fill((242, 218, 185, alpha))
            surface.blit(flash, grid_rect.topleft)

        # Grid border
        pygame.draw.rect(surface, (80, 60, 40), grid_rect, width=2)

    def draw_overlay(
        self,
        surface:   pygame.Surface,
        grid_rect: pygame.Rect,
    ) -> None:
        """
        Draw HUD text on top of the portrait (or anywhere) while active.
        Called from game._render() after draw_portrait_on_grid().
        """
        if not self.is_active:
            return

        self._ensure_fonts()

        # Unlock banner (first ~3 s)
        if self._banner_timer > 0:
            alpha = min(255, self._banner_timer * 4)
            self._draw_banner(
                surface, grid_rect,
                "EASTER EGG UNLOCKED",
                sub="Life finds a way.",
                alpha=alpha,
            )
            return

        # Persistent HUD
        n   = self._portrait_idx + 1
        hud = self._font_md.render(
            f"Portrait {n} / {len(_PORTRAITS)}   "
            f"click left: prev   click right: next   ESC: exit",
            True, (242, 218, 185),
        )
        bx = grid_rect.x + (grid_rect.width - hud.get_width()) // 2
        by = grid_rect.y + 8
        bg = pygame.Surface((hud.get_width() + 20, hud.get_height() + 8), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 170))
        surface.blit(bg,  (bx - 10, by - 2))
        surface.blit(hud, (bx, by + 2))

    # ── helpers ─────────────────────────────────────────────────────────────
    def _draw_grid_lines(self, surface: pygame.Surface, grid_rect: pygame.Rect) -> None:
        """Draw faint cell boundaries over the portrait for the CA aesthetic."""
        cw = grid_rect.width  // self.cols
        ch = grid_rect.height // self.rows
        if cw < 4:
            return   # cells too small, skip
        line_color = (0, 0, 0, 30)
        overlay    = pygame.Surface((grid_rect.width, grid_rect.height), pygame.SRCALPHA)
        for col in range(0, self.cols + 1):
            x = col * cw
            pygame.draw.line(overlay, line_color, (x, 0), (x, grid_rect.height))
        for row in range(0, self.rows + 1):
            y = row * ch
            pygame.draw.line(overlay, line_color, (0, y), (grid_rect.width, y))
        surface.blit(overlay, grid_rect.topleft)

    def _draw_banner(
        self,
        surface:   pygame.Surface,
        grid_rect: pygame.Rect,
        main:      str,
        sub:       str   = "",
        alpha:     int   = 220,
    ) -> None:
        color  = (242, 218, 185)
        box_w, box_h = 480, 80
        bx = grid_rect.x + (grid_rect.width  - box_w) // 2
        by = grid_rect.y + (grid_rect.height - box_h) // 2

        bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        bg.fill((10, 8, 5, min(240, alpha + 20)))
        surface.blit(bg, (bx, by))

        border = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        pygame.draw.rect(border, (*color, alpha), (0, 0, box_w, box_h),
                         width=2, border_radius=10)
        surface.blit(border, (bx, by))

        m = self._font_xl.render(main, True, color)
        surface.blit(m, m.get_rect(centerx=bx + box_w // 2, top=by + 12))
        if sub:
            s = self._font_md.render(sub, True, (120, 100, 80))
            surface.blit(s, s.get_rect(centerx=bx + box_w // 2, top=by + 52))

    def _ensure_fonts(self) -> None:
        if self._font_xl is None:
            self._font_xl = pygame.font.SysFont("Segoe UI", 32, bold=True)
            self._font_md = pygame.font.SysFont("Segoe UI", 15)

    def _reset(self) -> None:
        self._state        = "idle"
        self._seq_pos      = 0
        self._banner_timer = 0
        self._flash_frames = 0

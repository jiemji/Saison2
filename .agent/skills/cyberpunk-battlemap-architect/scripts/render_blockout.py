"""Render a deterministic 3/4 isometric 3D blockout PNG from a map-editor JSON file.

Usage:
    python render_blockout.py <input.json> <output.png> [--width 1600] [--height 900]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

RGB = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]

BACKGROUND_COLOR: RGB = (20, 24, 32)

# Default color palette per element type (top face base color)
TYPE_COLORS: Dict[str, RGB] = {
    "wall": (82, 96, 114),       # Slate charcoal
    "tall": (124, 58, 237),      # Violet
    "cover": (217, 119, 6),      # Amber orange
    "table": (180, 101, 28),     # Warm ochre brown
    "glass": (56, 189, 248),     # Cyan (rendered semi-transparent)
    "pillar": (220, 38, 38),     # Crimson red
    "stairs": (16, 185, 129),    # Emerald green
    "door": (234, 179, 8),       # Gold yellow
    "zone": (34, 211, 238),      # Bright aqua overlay
}


def parse_hex_color(value: Optional[str]) -> Optional[RGB]:
    """Parse '#rrggbb' or '#rgb' into an RGB tuple."""
    if not value or not isinstance(value, str):
        return None
    s = value.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        return None
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return None


def shade(color: RGB, factor: float) -> RGB:
    """Scale RGB brightness by factor, clamped to 0..255."""
    return (
        max(0, min(255, int(round(color[0] * factor)))),
        max(0, min(255, int(round(color[1] * factor)))),
        max(0, min(255, int(round(color[2] * factor)))),
    )


def terrain_color(h: float) -> RGB:
    """Return neutral terrain base color encoded cleanly by elevation."""
    if h < 0:
        return (72, 108, 138)    # Recessed slate-blue for pits/basins
    if h == 0:
        return (172, 178, 186)   # Clean mid-light neutral grey for 0h floor
    # Stepped plateaus grow slightly brighter with elevation
    lift = min(46, int(round(h * 16)))
    return (min(242, 194 + lift), min(240, 192 + lift), min(234, 186 + lift))


class IsoProjector:
    """Orthographic 3/4 isometric projector (North=top-left, East=top-right)."""

    def __init__(self, tw: float, th: float, zh: float, ox: float = 0.0, oy: float = 0.0) -> None:
        self.tw = tw
        self.th = th
        self.zh = zh
        self.ox = ox
        self.oy = oy

    def project(self, gx: float, gy: float, gz: float) -> Tuple[float, float]:
        sx = self.ox + (gx + gy) * (self.tw * 0.5)
        sy = self.oy + (gy - gx) * (self.th * 0.5) - gz * self.zh
        return (sx, sy)


def compute_bounds(
    cols: int,
    rows: int,
    heights: List[List[Optional[float]]],
    elements: List[dict],
    slab_base: float,
    th_ratio: float,
    zh_ratio: float,
) -> Tuple[float, float, float, float]:
    """Compute unscaled (tw=1.0) projected bounding box (min_x, min_y, max_x, max_y)."""
    cell_max_z: List[List[Optional[float]]] = [
        [float(heights[y][x]) if heights[y][x] is not None else None for x in range(cols)]
        for y in range(rows)
    ]
    for el in elements:
        eh = float(el.get("height", 0) or 0)
        for cell in el.get("cells", []):
            cx, cy = int(cell["x"]), int(cell["y"])
            if 0 <= cx < cols and 0 <= cy < rows and cell_max_z[cy][cx] is not None:
                cell_max_z[cy][cx] = max(cell_max_z[cy][cx], float(heights[cy][cx]) + eh)

    proj = IsoProjector(1.0, th_ratio, zh_ratio)
    xs: List[float] = []
    ys: List[float] = []
    for gy in range(rows + 1):
        for gx in range(cols + 1):
            local_max: Optional[float] = None
            for dy in (-1, 0):
                for dx in (-1, 0):
                    cy, cx = gy + dy, gx + dx
                    if 0 <= cy < rows and 0 <= cx < cols and cell_max_z[cy][cx] is not None:
                        val = cell_max_z[cy][cx]
                        local_max = val if local_max is None else max(local_max, val)
            if local_max is None:
                continue
            for gz in (slab_base, local_max):
                px, py = proj.project(gx, gy, gz)
                xs.append(px)
                ys.append(py)
    if not xs:
        return (0.0, 0.0, 1.0, 1.0)
    return (min(xs), min(ys), max(xs), max(ys))


def draw_prism(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_bot: float,
    z_top: float,
    base_color: RGB,
    alpha: int = 255,
    outline: Optional[RGBA] = None,
) -> None:
    """Draw a 3D isometric box prism (West face, South face, Top face)."""
    if z_top <= z_bot:
        # Flat quad at z_top
        top_poly = [
            proj.project(x0, y0, z_top),
            proj.project(x1, y0, z_top),
            proj.project(x1, y1, z_top),
            proj.project(x0, y1, z_top),
        ]
        draw.polygon(top_poly, fill=(*base_color, alpha), outline=outline)
        return

    c_top = (*base_color, alpha)
    c_west = (*shade(base_color, 0.72), alpha)
    c_south = (*shade(base_color, 0.56), alpha)

    p00_t = proj.project(x0, y0, z_top)
    p10_t = proj.project(x1, y0, z_top)
    p11_t = proj.project(x1, y1, z_top)
    p01_t = proj.project(x0, y1, z_top)

    p00_b = proj.project(x0, y0, z_bot)
    p01_b = proj.project(x0, y1, z_bot)
    p11_b = proj.project(x1, y1, z_bot)

    # West face (-x)
    draw.polygon([p00_t, p01_t, p01_b, p00_b], fill=c_west, outline=outline)
    # South face (+y)
    draw.polygon([p01_t, p11_t, p11_b, p01_b], fill=c_south, outline=outline)
    # Top face (+z)
    draw.polygon([p00_t, p10_t, p11_t, p01_t], fill=c_top, outline=outline)


def draw_cylinder_pillar(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    cx: float,
    cy: float,
    radius: float,
    z_bot: float,
    z_top: float,
    base_color: RGB,
    segments: int = 16,
) -> None:
    """Draw an octagonal/cylindrical column centered at (cx, cy)."""
    # Compute base & top ring vertices
    angles = [2.0 * math.pi * i / segments for i in range(segments)]
    top_pts = [proj.project(cx + radius * math.cos(a), cy + radius * math.sin(a), z_top) for a in angles]
    bot_pts = [proj.project(cx + radius * math.cos(a), cy + radius * math.sin(a), z_bot) for a in angles]

    # Front-facing segments have normal facing (-1, +1) -> cos(a)*(-1) + sin(a)*(+1) > 0
    for i in range(segments):
        j = (i + 1) % segments
        mid_a = 2.0 * math.pi * (i + 0.5) / segments
        nx, ny = math.cos(mid_a), math.sin(mid_a)
        vis = (-nx + ny) / math.sqrt(2.0)
        if vis > -0.1:
            # Shade smoothly from left-lit (0.85) to right-shaded (0.52)
            light = max(0.48, min(0.90, 0.70 - 0.18 * nx + 0.05 * ny))
            col = (*shade(base_color, light), 255)
            draw.polygon([top_pts[i], top_pts[j], bot_pts[j], bot_pts[i]], fill=col)

    draw.polygon(top_pts, fill=(*base_color, 255), outline=(40, 20, 20, 180))


def draw_stairs_cell(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x: int,
    y: int,
    z_bot: float,
    height: float,
    rotation: int,
    base_color: RGB,
    steps: int = 4,
) -> None:
    """Draw stepped stair treads rising according to rotation (0=N, 90=E, 180=S, 270=W)."""
    rot = rotation % 360
    outline = (*shade(base_color, 0.35), 220)
    # Order steps back-to-front for Painter's algorithm
    if rot == 0:
        # Ascending North (y-): draw back steps (near y) first, then toward y+1
        indices = range(steps)
        for i in indices:
            # i=0 is top step at y..y+1/steps, i=steps-1 is lowest step at y+1-1/steps..y+1
            y0 = y + i / steps
            y1 = y + (i + 1) / steps
            z_top = z_bot + height * (steps - i) / steps
            draw_prism(draw, proj, x, x + 1, y0, y1, z_bot, z_top, base_color, outline=outline)
    elif rot == 180:
        # Ascending South (y+): step i=0 is lowest at y, i=steps-1 is highest at y+1
        for i in range(steps):
            y0 = y + i / steps
            y1 = y + (i + 1) / steps
            z_top = z_bot + height * (i + 1) / steps
            draw_prism(draw, proj, x, x + 1, y0, y1, z_bot, z_top, base_color, outline=outline)
    elif rot == 90:
        # Ascending East (x+): back steps are highest at x+1, draw x+1 down to x
        for i in range(steps - 1, -1, -1):
            x0 = x + i / steps
            x1 = x + (i + 1) / steps
            z_top = z_bot + height * (i + 1) / steps
            draw_prism(draw, proj, x0, x1, y, y + 1, z_bot, z_top, base_color, outline=outline)
    else:
        # Ascending West (x-, 270°): highest at x, lowest at x+1; draw x+1 down to x
        for i in range(steps - 1, -1, -1):
            x0 = x + i / steps
            x1 = x + (i + 1) / steps
            z_top = z_bot + height * (steps - i) / steps
            draw_prism(draw, proj, x0, x1, y, y + 1, z_bot, z_top, base_color, outline=outline)


def draw_door_cell(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x: int,
    y: int,
    z_bot: float,
    height: float,
    rotation: int,
    base_color: RGB,
) -> None:
    """Draw a thin door panel centered in the cell, oriented by rotation."""
    rot = rotation % 360
    outline = (*shade(base_color, 0.35), 220)
    if rot in (0, 180):
        draw_prism(draw, proj, x + 0.05, x + 0.95, y + 0.38, y + 0.62, z_bot, z_bot + height, base_color, outline=outline)
    else:
        draw_prism(draw, proj, x + 0.38, x + 0.62, y + 0.05, y + 0.95, z_bot, z_bot + height, base_color, outline=outline)


def draw_element_cell(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x: int,
    y: int,
    ground_z: float,
    el: dict,
    color: RGB,
) -> None:
    """Render one cell of an element atop ground_z."""
    etype = str(el.get("type", "cover")).lower()
    eh = float(el.get("height", 0) or 0)
    rot = int(el.get("rotation", 0) or 0)

    if etype == "zone":
        z_surface = ground_z + max(0.0, eh)
        draw_prism(
            draw,
            proj,
            x + 0.02,
            x + 0.98,
            y + 0.02,
            y + 0.98,
            ground_z,
            z_surface,
            color,
            alpha=105 if eh == 0 else 190,
            outline=(*shade(color, 0.55), 210),
        )
        return

    if etype == "glass":
        draw_prism(
            draw,
            proj,
            x + 0.36,
            x + 0.64,
            y,
            y + 1,
            ground_z,
            ground_z + eh,
            color,
            alpha=120,
            outline=(22, 68, 96, 235),
        )
        return

    if etype == "pillar":
        draw_cylinder_pillar(
            draw,
            proj,
            x + 0.5,
            y + 0.5,
            radius=0.38,
            z_bot=ground_z,
            z_top=ground_z + max(0.2, eh),
            base_color=color,
        )
        return

    if etype == "stairs":
        draw_stairs_cell(draw, proj, x, y, ground_z, max(0.2, eh), rot, color)
        return

    if etype == "door":
        draw_door_cell(draw, proj, x, y, ground_z, max(0.5, eh), rot, color)
        return

    if etype == "table":
        # Distinct pedestal + overhanging tabletop cap
        ped_top = ground_z + max(0.15, eh * 0.72)
        cap_top = ground_z + max(0.25, eh)
        draw_prism(
            draw,
            proj,
            x + 0.22,
            x + 0.78,
            y + 0.22,
            y + 0.78,
            ground_z,
            ped_top,
            shade(color, 0.78),
            outline=(*shade(color, 0.35), 210),
        )
        draw_prism(
            draw,
            proj,
            x + 0.08,
            x + 0.92,
            y + 0.08,
            y + 0.92,
            ped_top,
            cap_top,
            color,
            outline=(*shade(color, 0.35), 220),
        )
        return

    if etype in ("cover", "tall"):
        inset = 0.07 if etype == "cover" else 0.05
        draw_prism(
            draw,
            proj,
            x + inset,
            x + 1.0 - inset,
            y + inset,
            y + 1.0 - inset,
            ground_z,
            ground_z + max(0.15, eh),
            color,
            outline=(*shade(color, 0.35), 220),
        )
        return

    # Default (wall and fallback)
    draw_prism(
        draw,
        proj,
        x,
        x + 1,
        y,
        y + 1,
        ground_z,
        ground_z + max(0.15, eh),
        color,
        outline=(*shade(color, 0.35), 220),
    )


def collect_elements_and_legend(
    elements: List[dict],
) -> Tuple[Dict[Tuple[int, int], List[Tuple[dict, RGB]]], List[str]]:
    """Index elements by (x, y) and build human-readable stdout legend lines."""
    cell_elements: Dict[Tuple[int, int], List[Tuple[dict, RGB]]] = {}
    summary_rows: List[str] = []
    for el in elements:
        etype = str(el.get("type", "cover")).lower()
        rgb = parse_hex_color(el.get("color")) or TYPE_COLORS.get(etype, (160, 160, 160))
        cells = el.get("cells", [])
        if not cells:
            continue
        xs = [int(c["x"]) for c in cells]
        ys = [int(c["y"]) for c in cells]
        hex_code = "#{:02x}{:02x}{:02x}".format(*rgb)
        summary_rows.append(
            f"  - {el.get('id')} | type={etype} | h={el.get('height')} | rot={el.get('rotation', 0)} | "
            f"color={hex_code} | label='{el.get('label', '')}' | bbox=({min(xs)}..{max(xs)}, {min(ys)}..{max(ys)}) | cells={len(cells)}"
        )
        for c in cells:
            key = (int(c["x"]), int(c["y"]))
            cell_elements.setdefault(key, []).append((el, rgb))
    return cell_elements, summary_rows


def print_blockout_summary(
    output_path: Path,
    view: str,
    cols: int,
    rows: int,
    width: int,
    height: int,
    min_h: float,
    max_h: float,
    summary_rows: List[str],
) -> None:
    print(f"Rendered blockout ({view}): {output_path}")
    print(f"Grid: {cols}x{rows} (ratio {cols / rows:.2f}:1) | Canvas: {width}x{height} | Elevations: {min_h}h .. {max_h}h")
    print("Legend / Element color mapping:")
    for row in summary_rows:
        print(row)


def draw_topdown_shadow_rect(
    draw: ImageDraw.ImageDraw,
    rect: Tuple[float, float, float, float],
    offset: float,
    bounds: Tuple[float, float, float, float],
    alpha: int,
) -> None:
    """Draw a SE directional shadow rectangle clipped strictly inside the map slab."""
    if offset <= 0.5:
        return
    sx0 = max(bounds[0], rect[0] + offset)
    sy0 = max(bounds[1], rect[1] + offset)
    sx1 = min(bounds[2], rect[2] + offset)
    sy1 = min(bounds[3], rect[3] + offset)
    if sx1 > sx0 and sy1 > sy0:
        draw.rectangle([sx0, sy0, sx1, sy1], fill=(10, 14, 20, alpha))


def draw_topdown_element_shape(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    ox: float,
    oy: float,
    cell: float,
    el: dict,
    rgb: RGB,
    glass_cells: set,
) -> None:
    """Draw one cell of an element in strict 90-degree top-down (Google Maps) projection."""
    etype = str(el.get("type", "cover")).lower()
    rot = int(el.get("rotation", 0) or 0) % 360
    x0 = ox + x * cell
    y0 = oy + y * cell
    x1 = x0 + cell
    y1 = y0 + cell
    outline = (*shade(rgb, 0.35), 230)

    if etype == "pillar":
        r = cell * 0.36
        cx, cy = x0 + cell * 0.5, y0 + cell * 0.5
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*rgb, 255), outline=outline, width=2)
        ri = r * 0.62
        draw.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=(*shade(rgb, 1.12), 255))
        return

    if etype == "glass":
        is_ns = (x, y - 1) in glass_cells or (x, y + 1) in glass_cells
        if is_ns:
            gx0, gy0, gx1, gy1 = x0 + cell * 0.38, y0, x0 + cell * 0.62, y1
        else:
            gx0, gy0, gx1, gy1 = x0, y0 + cell * 0.38, x1, y0 + cell * 0.62
        draw.rectangle([gx0, gy0, gx1, gy1], fill=(*rgb, 145), outline=(22, 68, 96, 240), width=2)
        return

    if etype == "stairs":
        steps = 5
        for i in range(steps):
            frac = i / steps
            bright = 0.72 + 0.36 * (i / max(1, steps - 1))
            col = (*shade(rgb, bright), 255)
            if rot == 0:  # Climb North (y-)
                sy1 = y1 - frac * cell
                sy0 = y1 - (i + 1) / steps * cell
                draw.rectangle([x0 + 2, sy0, x1 - 2, sy1], fill=col, outline=outline)
            elif rot == 180:  # Climb South (y+)
                sy0 = y0 + frac * cell
                sy1 = y0 + (i + 1) / steps * cell
                draw.rectangle([x0 + 2, sy0, x1 - 2, sy1], fill=col, outline=outline)
            elif rot == 90:  # Climb East (x+)
                sx0 = x0 + frac * cell
                sx1 = x0 + (i + 1) / steps * cell
                draw.rectangle([sx0, y0 + 2, sx1, y1 - 2], fill=col, outline=outline)
            else:  # Climb West (x-, 270)
                sx1 = x1 - frac * cell
                sx0 = x1 - (i + 1) / steps * cell
                draw.rectangle([sx0, y0 + 2, sx1, y1 - 2], fill=col, outline=outline)
        return

    if etype == "door":
        if rot in (0, 180):
            draw.rectangle([x0 + cell * 0.06, y0 + cell * 0.38, x1 - cell * 0.06, y0 + cell * 0.62], fill=(*rgb, 255), outline=outline, width=2)
        else:
            draw.rectangle([x0 + cell * 0.38, y0 + cell * 0.06, x0 + cell * 0.62, y1 - cell * 0.06], fill=(*rgb, 255), outline=outline, width=2)
        return

    if etype == "table":
        pad = cell * 0.10
        draw.rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], fill=(*shade(rgb, 0.85), 255), outline=outline, width=2)
        pad2 = cell * 0.18
        draw.rectangle([x0 + pad2, y0 + pad2, x1 - pad2, y1 - pad2], fill=(*rgb, 255), outline=(*shade(rgb, 0.55), 180))
        return

    if etype in ("cover", "tall"):
        pad = cell * (0.08 if etype == "cover" else 0.05)
        draw.rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], fill=(*rgb, 255), outline=outline, width=2)
        return

    # Wall & fallback: full cell with NW bevel highlight
    draw.rectangle([x0, y0, x1, y1], fill=(*rgb, 255), outline=outline, width=2)
    draw.line([x0 + 2, y0 + 2, x1 - 2, y0 + 2], fill=(*shade(rgb, 1.18), 200), width=2)
    draw.line([x0 + 2, y0 + 2, x0 + 2, y1 - 2], fill=(*shade(rgb, 1.12), 200), width=2)


def render_topdown_blockout(input_path: Path, output_path: Path, width: int, height: int) -> None:
    """Parse map JSON and render an exact 90-degree Google Maps / zenithal blockout PNG."""
    data = json.loads(input_path.read_text(encoding="utf-8"))
    cols = int(data["cols"])
    rows = int(data["rows"])
    heights: List[List[Optional[float]]] = data["heights"]
    elements: List[dict] = data.get("elements", [])

    flat_heights = [float(heights[y][x]) for y in range(rows) for x in range(cols) if heights[y][x] is not None]
    if not flat_heights:
        flat_heights = [0.0]
    min_h = min(flat_heights)
    max_h = max(flat_heights)

    def is_active(cx: int, cy: int) -> bool:
        return 0 <= cx < cols and 0 <= cy < rows and heights[cy][cx] is not None

    ss = 2
    cw, ch = width * ss, height * ss
    margin = 0.06
    cell = min(cw * (1.0 - 2.0 * margin) / cols, ch * (1.0 - 2.0 * margin) / rows)
    ox = (cw - cols * cell) * 0.5
    oy = (ch - rows * cell) * 0.5
    map_bounds = (ox, oy, ox + cols * cell, oy + rows * cell)
    shadow_per_h = cell * 0.28

    cell_elements, summary_rows = collect_elements_and_legend(elements)
    glass_cells = {
        (int(c["x"]), int(c["y"]))
        for el in elements
        if str(el.get("type", "")).lower() == "glass"
        for c in el.get("cells", [])
    }

    img = Image.new("RGB", (cw, ch), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(img, "RGBA")
    grid_outline: RGBA = (32, 38, 48, 130)

    # Pass 1: Terrain layers ascending by elevation, casting directional SE drop shadows onto lower layers
    unique_z = sorted(set(flat_heights))
    for idx, z in enumerate(unique_z):
        if idx > 0:
            for y in range(rows):
                for x in range(cols):
                    if heights[y][x] is None or float(heights[y][x]) != z:
                        continue
                    de = max(0.0, z - float(heights[y][x + 1])) if is_active(x + 1, y) else 0.0
                    ds = max(0.0, z - float(heights[y + 1][x])) if is_active(x, y + 1) else 0.0
                    dse = max(0.0, z - float(heights[y + 1][x + 1])) if is_active(x + 1, y + 1) else 0.0
                    delta = max(de, ds, dse)
                    if delta > 0:
                        rect = (ox + x * cell, oy + y * cell, ox + (x + 1) * cell, oy + (y + 1) * cell)
                        draw_topdown_shadow_rect(draw, rect, delta * shadow_per_h, map_bounds, alpha=95)

        t_col = terrain_color(z)
        for y in range(rows):
            for x in range(cols):
                if heights[y][x] is None or float(heights[y][x]) != z:
                    continue
                x0, y0 = ox + x * cell, oy + y * cell
                x1, y1 = x0 + cell, y0 + cell
                draw.rectangle([x0, y0, x1, y1], fill=(*t_col, 255), outline=grid_outline)
                # Subtle inner pit shadow on border-adjacent sunken cells so negative depth reads cleanly
                if z < 0 and (not is_active(x, y - 1) or not is_active(x - 1, y)):
                    pit_sh = min(cell * 0.4, abs(z) * shadow_per_h)
                    if not is_active(x, y - 1):
                        draw.rectangle([x0, y0, x1, y0 + pit_sh], fill=(10, 14, 20, 85))
                    if not is_active(x - 1, y):
                        draw.rectangle([x0, y0, x0 + pit_sh, y1], fill=(10, 14, 20, 85))
                # Sharp outer border or cliff bevel along drops / void edges
                if not is_active(x, y - 1):
                    draw.line([x0, y0, x1, y0], fill=(42, 50, 64, 230), width=3)
                if not is_active(x - 1, y):
                    draw.line([x0, y0, x0, y1], fill=(42, 50, 64, 230), width=3)
                if not is_active(x + 1, y) or float(heights[y][x + 1]) < z:
                    draw.line([x1, y0, x1, y1], fill=(22, 26, 34, 220), width=3)
                if not is_active(x, y + 1) or float(heights[y + 1][x]) < z:
                    draw.line([x0, y1, x1, y1], fill=(22, 26, 34, 220), width=3)

    # Pass 2: Zone floor overlays
    for (x, y), items in cell_elements.items():
        if not is_active(x, y):
            continue
        for el, rgb in items:
            if str(el.get("type", "")).lower() != "zone":
                continue
            eh = float(el.get("height", 0) or 0)
            x0, y0 = ox + x * cell, oy + y * cell
            draw.rectangle(
                [x0 + 2, y0 + 2, x0 + cell - 2, y0 + cell - 2],
                fill=(*rgb, 105 if eh == 0 else 185),
                outline=(*shade(rgb, 0.55), 220),
                width=2,
            )

    # Pass 3: Solid & glass elements grouped by (top_z, is_glass), casting shadows before drawing shapes
    buckets: Dict[Tuple[float, int], List[Tuple[int, int, dict, RGB]]] = {}
    for (x, y), items in cell_elements.items():
        if not is_active(x, y):
            continue
        hz = float(heights[y][x])
        for el, rgb in items:
            etype = str(el.get("type", "cover")).lower()
            if etype == "zone":
                continue
            eh = max(0.15, float(el.get("height", 0) or 0))
            key = (round(hz + eh, 3), 1 if etype == "glass" else 0)
            buckets.setdefault(key, []).append((x, y, el, rgb))

    for _, group in sorted(buckets.items()):
        # Group directional shadows first so adjacent cells at the same height never darken each other
        for x, y, el, _ in group:
            etype = str(el.get("type", "cover")).lower()
            eh = max(0.15, float(el.get("height", 0) or 0))
            off = eh * shadow_per_h
            x0, y0 = ox + x * cell, oy + y * cell
            if etype == "pillar":
                r = cell * 0.36
                cx = min(map_bounds[2] - r, x0 + cell * 0.5 + off)
                cy = min(map_bounds[3] - r, y0 + cell * 0.5 + off)
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 14, 20, 105))
            elif etype == "glass":
                is_ns = (x, y - 1) in glass_cells or (x, y + 1) in glass_cells
                rect = (x0 + cell * 0.38, y0, x0 + cell * 0.62, y0 + cell) if is_ns else (x0, y0 + cell * 0.38, x0 + cell, y0 + cell * 0.62)
                draw_topdown_shadow_rect(draw, rect, off * 0.85, map_bounds, alpha=55)
            else:
                pad = cell * (0.10 if etype == "table" else (0.08 if etype == "cover" else (0.05 if etype == "tall" else 0.0)))
                rect = (x0 + pad, y0 + pad, x0 + cell - pad, y0 + cell - pad)
                draw_topdown_shadow_rect(draw, rect, off, map_bounds, alpha=105)

        for x, y, el, rgb in group:
            draw_topdown_element_shape(draw, x, y, ox, oy, cell, el, rgb, glass_cells)

    final_img = img.resize((width, height), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path, format="PNG")
    print_blockout_summary(output_path, "topdown", cols, rows, width, height, min_h, max_h, summary_rows)


def render_blockout(input_path: Path, output_path: Path, width: int, height: int, view: str = "iso") -> None:
    """Parse map JSON and render either a 3/4 isometric or 90-degree top-down blockout PNG."""
    if view == "topdown":
        render_topdown_blockout(input_path, output_path, width, height)
        return

    data = json.loads(input_path.read_text(encoding="utf-8"))
    cols = int(data["cols"])
    rows = int(data["rows"])
    heights: List[List[Optional[float]]] = data["heights"]
    elements: List[dict] = data.get("elements", [])

    flat_heights = [float(heights[y][x]) for y in range(rows) for x in range(cols) if heights[y][x] is not None]
    if not flat_heights:
        flat_heights = [0.0]
    min_h = min(flat_heights)
    max_h = max(flat_heights)
    slab_base = min(0.0, min_h) - 0.5

    th_ratio = 0.50
    zh_ratio = 0.55

    # Supersample 2x for crisp anti-aliased edges
    ss = 2
    cw, ch = width * ss, height * ss

    bmin_x, bmin_y, bmax_x, bmax_y = compute_bounds(
        cols, rows, heights, elements, slab_base, th_ratio, zh_ratio
    )
    span_x = max(1e-6, bmax_x - bmin_x)
    span_y = max(1e-6, bmax_y - bmin_y)

    margin = 0.07
    avail_w = cw * (1.0 - 2.0 * margin)
    avail_h = ch * (1.0 - 2.0 * margin)
    tw = min(avail_w / span_x, avail_h / span_y)
    th = tw * th_ratio
    zh = tw * zh_ratio

    ox = (cw - span_x * tw) * 0.5 - bmin_x * tw
    oy = (ch - span_y * tw) * 0.5 - bmin_y * tw
    proj = IsoProjector(tw, th, zh, ox, oy)

    cell_elements, summary_rows = collect_elements_and_legend(elements)

    img = Image.new("RGB", (cw, ch), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(img, "RGBA")

    # Exact Painter's algorithm: North->South (y ascending), East->West (x descending)
    for y in range(rows):
        for x in range(cols - 1, -1, -1):
            raw_h = heights[y][x]
            if raw_h is None:
                continue
            hz = float(raw_h)
            t_col = terrain_color(hz)
            grid_outline: RGBA = (32, 38, 48, 125)
            draw_prism(draw, proj, x, x + 1, y, y + 1, slab_base, hz, t_col, outline=grid_outline)

            items = cell_elements.get((x, y))
            if items:
                # Zones first, then opaque structures, then translucent glass last
                ordered = sorted(
                    items,
                    key=lambda pair: 0 if pair[0].get("type") == "zone" else (2 if pair[0].get("type") == "glass" else 1),
                )
                for el, rgb in ordered:
                    draw_element_cell(draw, proj, x, y, hz, el, rgb)

    final_img = img.resize((width, height), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path, format="PNG")
    print_blockout_summary(output_path, "iso", cols, rows, width, height, min_h, max_h, summary_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 3/4 isometric or 90-degree top-down blockout from map-editor JSON.")
    parser.add_argument("input_json", type=Path, help="Path to map-editor JSON file")
    parser.add_argument("output_png", type=Path, help="Output PNG path")
    parser.add_argument("--view", choices=["iso", "topdown"], default="iso", help="Camera projection: iso (3/4 diorama) or topdown (90° Google Maps)")
    parser.add_argument("--width", type=int, default=1600, help="Output width in pixels (default: 1600)")
    parser.add_argument("--height", type=int, default=900, help="Output height in pixels (default: 900)")
    args = parser.parse_args()
    render_blockout(args.input_json, args.output_png, args.width, args.height, args.view)


if __name__ == "__main__":
    main()

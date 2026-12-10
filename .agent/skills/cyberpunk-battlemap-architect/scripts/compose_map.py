"""Compose a geometrically exact 2.5D isometric VTT battlemap from a map-editor JSON.

Projects tileable terrain/wall textures onto the exact `cols x rows` isometric
relief and composites RGBA PNG sprites (or procedural isometric prop fallbacks)
at exact `(x, y, heights[y][x])` coordinates with contact shadows and lighting.

Usage:
    python compose_map.py <input.json> <output.png> [--theme jungle_vietnam]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from render_blockout import IsoProjector, compute_bounds, parse_hex_color, shade

RGB = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]

SKILL_ROOT = Path(__file__).resolve().parent.parent


def hex_to_rgb(value: str, fallback: RGB = (20, 26, 24)) -> RGB:
    return parse_hex_color(value) or fallback


def cell_rng(seed: int, x: int, y: int, salt: int = 0) -> np.random.Generator:
    digest = hashlib.blake2b(f"{seed}:{x}:{y}:{salt}".encode(), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "little"))


# ---------------------------------------------------------------------------
# Seamless procedural 256x256 texture synthesis (NumPy) + PNG asset loader
# ---------------------------------------------------------------------------

def periodic_fbm(size: int, seed: int, octaves: Tuple[int, ...] = (8, 16, 32, 64)) -> np.ndarray:
    """Generate a seamless periodic 2D fractal noise field in [0, 1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    for idx, freq in enumerate(octaves):
        amp = 0.5 ** idx
        grid = rng.random((freq, freq), dtype=np.float32)
        pil_grid = Image.fromarray((grid * 255.0).astype(np.uint8), mode="L")
        # Tile 3x3 before resizing to guarantee seamless periodic wrap
        tiled = Image.new("L", (freq * 3, freq * 3))
        for ty in range(3):
            for tx in range(3):
                tiled.paste(pil_grid, (tx * freq, ty * freq))
        up = tiled.resize((size * 3, size * 3), Image.Resampling.BICUBIC)
        crop = np.asarray(up.crop((size, size, size * 2, size * 2)), dtype=np.float32) / 255.0
        acc += crop * amp
        amp_sum += amp
    return np.clip(acc / max(1e-6, amp_sum), 0.0, 1.0)


def make_tiled(tex: Image.Image, nx: int = 2, ny: int = 4) -> Image.Image:
    """Tile a seamless base texture nx by ny times for wrap-free affine crops."""
    tw, th = tex.size
    out = Image.new("RGB", (tw * nx, th * ny))
    for iy in range(ny):
        for ix in range(nx):
            out.paste(tex, (ix * tw, iy * th))
    return out


def synthesize_texture(kind: str, size: int = 256) -> Image.Image:
    """Create a rich, seamless 256x256 procedural texture for the given material kind."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    if kind == "compound_ground":
        n = periodic_fbm(size, 101)
        # Red laterite mud base
        r = 112 + n * 42
        g = 62 + n * 24
        b = 44 + n * 18
        # Rusted pierced-steel planking (PSP mats) bands with ribs & punch holes
        plank = ((np.sin(yy * (2.0 * math.pi / 32.0)) * 0.5 + 0.5) ** 0.6)
        rib = (np.sin(xx * (2.0 * math.pi / 16.0)) > 0.4).astype(np.float32)
        hole = (((xx % 16 - 8) ** 2 + (yy % 16 - 8) ** 2) < 11.0).astype(np.float32)
        psp_mask = np.clip((n * 1.4 - 0.15) * (1.0 - hole * 0.85), 0.0, 0.88)
        steel_r = 108 + plank * 24 - rib * 14
        steel_g = 96 + plank * 20 - rib * 12
        steel_b = 88 + plank * 16 - rib * 10
        r = r * (1.0 - psp_mask) + steel_r * psp_mask
        g = g * (1.0 - psp_mask) + steel_g * psp_mask
        b = b * (1.0 - psp_mask) + steel_b * psp_mask
    elif kind == "outer_firelane":
        n1 = periodic_fbm(size, 202)
        n2 = periodic_fbm(size, 203, (4, 8, 16))
        puddle = np.clip((0.36 - n2) * 5.0, 0.0, 0.65)
        r = 132 + (n1 - 0.5) * 46
        g = 72 + (n1 - 0.5) * 28
        b = 46 + (n1 - 0.5) * 20
        r = r * (1.0 - puddle) + 74 * puddle
        g = g * (1.0 - puddle) + 84 * puddle
        b = b * (1.0 - puddle) + 82 * puddle
    elif kind == "outer_jungle":
        n1 = periodic_fbm(size, 301)
        n2 = periodic_fbm(size, 302, (8, 16, 48))
        moss = np.clip((n2 - 0.35) * 2.2, 0.0, 1.0)
        r = (92 * (1.0 - moss) + 46 * moss) + (n1 - 0.5) * 28
        g = (68 * (1.0 - moss) + 88 * moss) + (n1 - 0.5) * 32
        b = (42 * (1.0 - moss) + 44 * moss) + (n1 - 0.5) * 18
    elif kind == "elevated":
        n1 = periodic_fbm(size, 401)
        n2 = periodic_fbm(size, 402, (6, 12, 24))
        moss = np.clip((n2 - 0.62) * 3.0, 0.0, 0.55)
        base = 152 + (n1 - 0.5) * 32
        r = base * (1.0 - moss) + 76 * moss
        g = (base - 2) * (1.0 - moss) + 102 * moss
        b = (base - 8) * (1.0 - moss) + 70 * moss
    elif kind == "cliff":
        n1 = periodic_fbm(size, 501)
        streak = periodic_fbm(size, 502, (32, 64))
        drip = np.clip(np.sin(xx * (2.0 * math.pi / 32.0)) * 0.5 + streak * 0.6 - 0.65, 0.0, 0.6)
        base = 128 + (n1 - 0.5) * 28
        r = base * (1.0 - drip) + 64 * drip
        g = (base - 3) * (1.0 - drip) + 86 * drip
        b = (base - 8) * (1.0 - drip) + 60 * drip
    elif kind == "cutaway_soil":
        n = periodic_fbm(size, 601)
        v_norm = yy / float(size)
        # Top red clay, middle brown subsoil, bottom dark bedrock
        r = np.where(v_norm < 0.35, 118, np.where(v_norm < 0.72, 82, 54)) + (n - 0.5) * 26
        g = np.where(v_norm < 0.35, 62, np.where(v_norm < 0.72, 54, 52)) + (n - 0.5) * 18
        b = np.where(v_norm < 0.35, 42, np.where(v_norm < 0.72, 42, 56)) + (n - 0.5) * 16
    elif kind == "wall":
        n = periodic_fbm(size, 701)
        # Sandbag courses (horizontal wavy rows)
        row_phase = (yy / 20.0)
        bag_seam = (np.abs(np.sin(row_phase * math.pi)) < 0.14).astype(np.float32)
        col_shift = ((yy // 20) % 2) * 16.0
        col_seam = (np.abs(np.sin((xx + col_shift) / 32.0 * math.pi)) < 0.12).astype(np.float32)
        seam = np.maximum(bag_seam, col_seam)
        r = 128 + (n - 0.5) * 24 - seam * 38
        g = 120 + (n - 0.5) * 22 - seam * 36
        b = 92 + (n - 0.5) * 18 - seam * 28
    elif kind == "wall_cap":
        n = periodic_fbm(size, 801)
        corrug = np.sin(xx * (2.0 * math.pi / 12.0)) * 16.0
        rust = np.clip((n - 0.45) * 2.4, 0.0, 0.75)
        r = (92 + corrug) * (1.0 - rust) + (126 + corrug) * rust
        g = (96 + corrug) * (1.0 - rust) + (78 + corrug) * rust
        b = (94 + corrug) * (1.0 - rust) + (56 + corrug) * rust
    elif kind == "water":
        n1 = periodic_fbm(size, 901, (8, 16, 32))
        n2 = periodic_fbm(size, 902, (16, 32, 64))
        caustic = np.clip((0.58 - np.abs(n2 - 0.5) * 4.5), 0.0, 0.5)
        r = 42 + n1 * 18 + caustic * 24
        g = 78 + n1 * 26 + caustic * 36
        b = 64 + n1 * 22 + caustic * 28
    else:
        n = periodic_fbm(size, 999)
        r = g = b = 128 + (n - 0.5) * 32

    arr = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def load_theme_textures(theme: dict, theme_dir: Path) -> Dict[str, Tuple[Image.Image, Image.Image, Image.Image]]:
    """Load custom PNG textures from theme_dir or fall back to synthesized procedural textures.

    Returns dict[kind] -> (top_tiled_2x2, west_shaded_2x4, south_shaded_2x4).
    """
    tex_cfg: Dict[str, str] = theme.get("textures", {})
    all_kinds = {
        "compound_ground",
        "outer_firelane",
        "outer_jungle",
        "elevated",
        "cliff",
        "cutaway_soil",
        "wall",
        "wall_cap",
        "water",
    }
    all_kinds.update(tex_cfg.keys())

    bank: Dict[str, Tuple[Image.Image, Image.Image, Image.Image]] = {}
    for kind in all_kinds:
        rel = tex_cfg.get(kind)
        path = (theme_dir / rel) if rel else None
        if path and path.exists():
            base = Image.open(path).convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
        else:
            base = synthesize_texture(kind, 256)

        arr = np.asarray(base, dtype=np.float32)
        west_base = Image.fromarray(np.clip(arr * 0.74, 0, 255).astype(np.uint8), mode="RGB")
        south_base = Image.fromarray(np.clip(arr * 0.58, 0, 255).astype(np.uint8), mode="RGB")

        bank[kind] = (
            make_tiled(base, 2, 2),
            make_tiled(west_base, 2, 4),
            make_tiled(south_base, 2, 4),
        )
    return bank


# ---------------------------------------------------------------------------
# Affine-projected textured 3D isometric prism renderer
# ---------------------------------------------------------------------------

def paste_affine_quad(
    canvas: Image.Image,
    poly: List[Tuple[float, float]],
    src_tex: Image.Image,
    affine: Tuple[float, float, float, float, float, float],
    outline: Optional[RGBA] = None,
) -> None:
    """Warp src_tex onto an arbitrary screen quad using tight bbox affine transform."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    bx0 = max(0, int(math.floor(min(xs))))
    by0 = max(0, int(math.floor(min(ys))))
    bx1 = min(canvas.width, int(math.ceil(max(xs))) + 1)
    by1 = min(canvas.height, int(math.ceil(max(ys))) + 1)
    bw, bh = bx1 - bx0, by1 - by0
    if bw <= 0 or bh <= 0:
        return

    patch = src_tex.transform((bw, bh), Image.Transform.AFFINE, affine, resample=Image.Resampling.BILINEAR)
    local_poly = [(px - bx0, py - by0) for (px, py) in poly]
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).polygon(local_poly, fill=255)
    canvas.paste(patch, (bx0, by0), mask)

    if outline is not None:
        draw = ImageDraw.Draw(canvas, "RGBA")
        draw.line([*poly, poly[0]], fill=outline, width=1)


def draw_textured_prism(
    canvas: Image.Image,
    proj: IsoProjector,
    tex_bank: Dict[str, Tuple[Image.Image, Image.Image, Image.Image]],
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_bot: float,
    z_top: float,
    top_kind: str,
    side_kind: str,
    grid_outline: Optional[RGBA] = None,
    tex_scale_cell: float = 128.0,
) -> None:
    """Draw a textured 3D prism (West face, South face, Top face) with seamless UV tiling."""
    tw, th, zh = proj.tw, proj.th, proj.zh
    ox, oy = proj.ox, proj.oy

    p00_t = proj.project(x0, y0, z_top)
    p10_t = proj.project(x1, y0, z_top)
    p11_t = proj.project(x1, y1, z_top)
    p01_t = proj.project(x0, y1, z_top)

    if z_top > z_bot:
        p00_b = proj.project(x0, y0, z_bot)
        p01_b = proj.project(x0, y1, z_bot)
        p11_b = proj.project(x1, y1, z_bot)

        _, west_tex, south_tex = tex_bank[side_kind]
        y_base = int(math.floor(y0)) - (int(math.floor(y0)) % 2)
        x_base = int(math.floor(x0)) - (int(math.floor(x0)) % 2)

        # West face (x = x0, varying gy and gz)
        w_poly = [p00_t, p01_t, p01_b, p00_b]
        wbx0 = max(0, int(math.floor(min(p[0] for p in w_poly))))
        wby0 = max(0, int(math.floor(min(p[1] for p in w_poly))))
        wa = tex_scale_cell / (tw * 0.5)
        wb = 0.0
        wc = tex_scale_cell * ((wbx0 - ox) / (tw * 0.5) - x0 - y_base)
        wd = -tex_scale_cell * (th / tw) / zh
        we = tex_scale_cell / zh
        wf = tex_scale_cell * (z_top - (oy - x0 * th + (wbx0 - ox) * (th / tw) - wby0) / zh)
        paste_affine_quad(canvas, w_poly, west_tex, (wa, wb, wc, wd, we, wf))

        # South face (y = y1, varying gx and gz)
        s_poly = [p01_t, p11_t, p11_b, p01_b]
        sbx0 = max(0, int(math.floor(min(p[0] for p in s_poly))))
        sby0 = max(0, int(math.floor(min(p[1] for p in s_poly))))
        sa = tex_scale_cell / (tw * 0.5)
        sb = 0.0
        sc = tex_scale_cell * ((sbx0 - ox) / (tw * 0.5) - y1 - x_base)
        sd = tex_scale_cell * (th / tw) / zh
        se = tex_scale_cell / zh
        sf = tex_scale_cell * (z_top - (oy + y1 * th - (sbx0 - ox) * (th / tw) - sby0) / zh)
        paste_affine_quad(canvas, s_poly, south_tex, (sa, sb, sc, sd, se, sf))

    # Top face (z = z_top)
    top_tex, _, _ = tex_bank[top_kind]
    t_poly = [p00_t, p10_t, p11_t, p01_t]
    tbx0 = max(0, int(math.floor(min(p[0] for p in t_poly))))
    tby0 = max(0, int(math.floor(min(p[1] for p in t_poly))))
    x_base = int(math.floor(x0)) - (int(math.floor(x0)) % 2)
    y_base = int(math.floor(y0)) - (int(math.floor(y0)) % 2)
    ta = tex_scale_cell / tw
    tb = -tex_scale_cell / th
    tc = tex_scale_cell * ((tbx0 - ox) / tw - (tby0 - oy + z_top * zh) / th - x_base)
    td = tex_scale_cell / tw
    te = tex_scale_cell / th
    tf = tex_scale_cell * ((tbx0 - ox) / tw + (tby0 - oy + z_top * zh) / th - y_base)
    paste_affine_quad(canvas, t_poly, top_tex, (ta, tb, tc, td, te, tf), outline=grid_outline)


# ---------------------------------------------------------------------------
# Procedural isometric prop & vegetation renderers (fallback when PNG absent)
# ---------------------------------------------------------------------------

def draw_shadow_ellipse(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, alpha: int = 115) -> None:
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(10, 14, 14, alpha))


def draw_iso_box_shaded(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    color: RGB,
    outline: Optional[RGBA] = None,
) -> None:
    p00t = proj.project(x0, y0, z1)
    p10t = proj.project(x1, y0, z1)
    p11t = proj.project(x1, y1, z1)
    p01t = proj.project(x0, y1, z1)
    p00b = proj.project(x0, y0, z0)
    p01b = proj.project(x0, y1, z0)
    p11b = proj.project(x1, y1, z0)
    draw.polygon([p00t, p01t, p01b, p00b], fill=(*shade(color, 0.74), 255), outline=outline)
    draw.polygon([p01t, p11t, p11b, p01b], fill=(*shade(color, 0.56), 255), outline=outline)
    draw.polygon([p00t, p10t, p11t, p01t], fill=(*color, 255), outline=outline)


def draw_brazier_prop(draw: ImageDraw.ImageDraw, proj: IsoProjector, x: int, y: int, z: float) -> None:
    cx, cy = proj.project(x + 0.5, y + 0.5, z)
    r = proj.tw * 0.22
    draw_shadow_ellipse(draw, cx, cy + r * 0.15, r * 1.65, r * 0.9, alpha=130)

    # Folding stools around the brazier
    for dx, dy in ((-0.36, 0.12), (0.34, 0.24), (0.28, -0.26)):
        sx, sy = proj.project(x + 0.5 + dx, y + 0.5 + dy, z)
        sr = proj.tw * 0.08
        draw.line([sx - sr * 0.6, sy, sx + sr * 0.6, sy - sr * 0.9], fill=(80, 68, 52, 255), width=2)
        draw.line([sx + sr * 0.6, sy, sx - sr * 0.6, sy - sr * 0.9], fill=(80, 68, 52, 255), width=2)
        draw.polygon(
            [(sx - sr, sy - sr * 0.8), (sx, sy - sr * 1.25), (sx + sr, sy - sr * 0.8), (sx, sy - sr * 0.45)],
            fill=(114, 118, 86, 255),
            outline=(45, 48, 36, 255),
        )

    # Perforated steel barrel brazier
    bh = proj.zh * 0.52
    draw.rectangle([cx - r * 0.65, cy - bh, cx + r * 0.65, cy], fill=(74, 58, 52, 255), outline=(35, 28, 25, 255))
    draw.ellipse([cx - r * 0.65, cy - r * 0.35, cx + r * 0.65, cy + r * 0.28], fill=(58, 44, 40, 255))
    draw.ellipse([cx - r * 0.65, cy - bh - r * 0.30, cx + r * 0.65, cy - bh + r * 0.30], fill=(220, 96, 24, 255), outline=(45, 34, 30, 255))
    # Perforation ember holes
    for row_f in (0.32, 0.58):
        for off_x in (-0.35, 0.0, 0.35):
            hx = cx + r * off_x
            hy = cy - bh * row_f
            draw.ellipse([hx - 2.2, hy - 2.2, hx + 2.2, hy + 2.2], fill=(255, 145, 40, 235))
    # Layered roaring flames
    flame_outer = [
        (cx - r * 0.55, cy - bh),
        (cx - r * 0.30, cy - bh * 1.75),
        (cx - r * 0.05, cy - bh * 1.45),
        (cx + r * 0.12, cy - bh * 2.05),
        (cx + r * 0.38, cy - bh * 1.55),
        (cx + r * 0.55, cy - bh),
    ]
    draw.polygon(flame_outer, fill=(255, 118, 20, 235))
    flame_inner = [
        (cx - r * 0.28, cy - bh),
        (cx - r * 0.05, cy - bh * 1.55),
        (cx + r * 0.15, cy - bh * 1.72),
        (cx + r * 0.28, cy - bh),
    ]
    draw.polygon(flame_inner, fill=(255, 224, 96, 245))


def draw_military_cover_prop(draw: ImageDraw.ImageDraw, proj: IsoProjector, x: int, y: int, z: float, seed: int) -> None:
    cx, cy = proj.project(x + 0.5, y + 0.5, z)
    draw_shadow_ellipse(draw, cx, cy + proj.th * 0.06, proj.tw * 0.44, proj.th * 0.42, alpha=105)
    rng = cell_rng(seed, x, y, 17)
    variant = int(rng.integers(0, 3))
    if variant == 0:
        draw_iso_box_shaded(draw, proj, x + 0.10, x + 0.56, y + 0.12, y + 0.58, z, z + 0.42, (108, 122, 82), (40, 48, 32, 230))
        draw_iso_box_shaded(draw, proj, x + 0.52, x + 0.90, y + 0.18, y + 0.62, z, z + 0.34, (142, 128, 92), (55, 48, 34, 230))
        draw_iso_box_shaded(draw, proj, x + 0.18, x + 0.66, y + 0.54, y + 0.90, z, z + 0.52, (92, 108, 72), (35, 44, 28, 230))
    elif variant == 1:
        draw_iso_box_shaded(draw, proj, x + 0.12, x + 0.88, y + 0.15, y + 0.85, z, z + 0.36, (132, 120, 86), (48, 44, 32, 230))
        draw_iso_box_shaded(draw, proj, x + 0.20, x + 0.62, y + 0.22, y + 0.64, z + 0.36, z + 0.58, (88, 106, 70), (34, 42, 28, 230))
        # Red fuel jerrycan
        draw_iso_box_shaded(draw, proj, x + 0.66, x + 0.86, y + 0.32, y + 0.64, z + 0.36, z + 0.64, (186, 48, 42), (72, 20, 18, 240))
    else:
        draw_iso_box_shaded(draw, proj, x + 0.10, x + 0.90, y + 0.12, y + 0.88, z, z + 0.46, (102, 114, 78), (38, 44, 30, 230))
        # Draped olive canvas tarp cap
        draw_iso_box_shaded(draw, proj, x + 0.14, x + 0.86, y + 0.16, y + 0.84, z + 0.40, z + 0.54, (124, 134, 92), (46, 52, 34, 230))


def draw_turret_prop(draw: ImageDraw.ImageDraw, proj: IsoProjector, x: int, y: int, z: float, h: float) -> None:
    bx, by = proj.project(x + 0.5, y + 0.5, z)
    r = proj.tw * 0.28
    draw_shadow_ellipse(draw, bx, by + proj.th * 0.08, r * 1.45, r * 0.82, alpha=130)

    # Sandbag collar ring around base
    for ang in np.linspace(0, math.pi * 1.85, 10):
        sbx = bx + math.cos(ang) * r * 1.05
        sby = by + math.sin(ang) * r * 0.52
        draw.ellipse([sbx - r * 0.28, sby - r * 0.18, sbx + r * 0.28, sby + r * 0.18], fill=(154, 140, 104, 255), outline=(68, 60, 44, 220))

    # Cylindrical/octagonal armored concrete-and-steel pedestal
    ped_top_z = z + h * 0.68
    _, ty = proj.project(x + 0.5, y + 0.5, ped_top_z)
    ped_r = r * 0.72
    draw.rectangle([bx - ped_r, ty, bx + ped_r, by], fill=(116, 124, 116, 255), outline=(42, 46, 44, 255))
    # Right side shade
    draw.rectangle([bx, ty, bx + ped_r, by], fill=(86, 94, 88, 255))
    draw.ellipse([bx - ped_r, ty - ped_r * 0.45, bx + ped_r, ty + ped_r * 0.45], fill=(138, 146, 136, 255), outline=(42, 46, 44, 255))

    # Armored rotating turret head
    draw_iso_box_shaded(draw, proj, x + 0.24, x + 0.76, y + 0.24, y + 0.76, ped_top_z, z + h * 0.98, (96, 112, 86), (34, 42, 32, 240))

    # Twin rotary barrels pointing South-East (+y)
    hx, hy = proj.project(x + 0.55, y + 0.65, ped_top_z + h * 0.16)
    ex, ey = proj.project(x + 0.82, y + 1.05, ped_top_z + h * 0.12)
    draw.line([hx - 3, hy - 2, ex - 3, ey - 2], fill=(42, 46, 48, 255), width=4)
    draw.line([hx + 3, hy + 2, ex + 3, ey + 2], fill=(56, 62, 64, 255), width=4)

    # Glowing red optical sensor lens
    lx, ly = proj.project(x + 0.56, y + 0.76, ped_top_z + h * 0.22)
    draw.ellipse([lx - 4, ly - 4, lx + 4, ly + 4], fill=(255, 42, 42, 255), outline=(90, 12, 12, 255))


def draw_wire_fence_cell(
    draw: ImageDraw.ImageDraw,
    proj: IsoProjector,
    x: int,
    y: int,
    z: float,
    h: float,
    orientation: str,
) -> None:
    """Draw a semi-transparent chain-link fence panel with steel posts and razor wire."""
    if orientation == "ns":
        x0, x1, y0, y1 = x + 0.46, x + 0.54, float(y), float(y + 1)
    else:
        x0, x1, y0, y1 = float(x), float(x + 1), y + 0.46, y + 0.54

    p0 = proj.project((x0 + x1) * 0.5, y0, z)
    p1 = proj.project((x0 + x1) * 0.5, y1, z)
    t0 = proj.project((x0 + x1) * 0.5, y0, z + h * 0.88)
    t1 = proj.project((x0 + x1) * 0.5, y1, z + h * 0.88)
    if orientation == "ew":
        p0 = proj.project(x0, (y0 + y1) * 0.5, z)
        p1 = proj.project(x1, (y0 + y1) * 0.5, z)
        t0 = proj.project(x0, (y0 + y1) * 0.5, z + h * 0.88)
        t1 = proj.project(x1, (y0 + y1) * 0.5, z + h * 0.88)

    # Semi-transparent steel mesh sheet
    draw.polygon([p0, p1, t1, t0], fill=(120, 150, 155, 68))

    # Diagonal wire diamond mesh lines
    steps = 6
    for i in range(steps + 1):
        f = i / steps
        bx = p0[0] + (p1[0] - p0[0]) * f
        by = p0[1] + (p1[1] - p0[1]) * f
        tx = t0[0] + (t1[0] - t0[0]) * f
        ty = t0[1] + (t1[1] - t0[1]) * f
        draw.line([bx, by, tx, ty], fill=(155, 175, 175, 115), width=1)
    for j in range(1, 4):
        vf = j / 4.0
        lx0 = p0[0] + (t0[0] - p0[0]) * vf
        ly0 = p0[1] + (t0[1] - p0[1]) * vf
        lx1 = p1[0] + (t1[0] - p1[0]) * vf
        ly1 = p1[1] + (t1[1] - p1[1]) * vf
        draw.line([lx0, ly0, lx1, ly1], fill=(155, 175, 175, 115), width=1)

    # Steel I-beam posts & top rail
    draw.line([p0, t0], fill=(82, 92, 92, 240), width=3)
    draw.line([p1, t1], fill=(82, 92, 92, 240), width=3)
    draw.line([t0, t1], fill=(95, 106, 106, 240), width=2)

    # Coiled razor wire loops along top
    coil_r = max(3.5, proj.tw * 0.08)
    for k in range(5):
        f = (k + 0.5) / 5.0
        cx = t0[0] + (t1[0] - t0[0]) * f
        cy = t0[1] + (t1[1] - t0[1]) * f - coil_r * 0.4
        draw.ellipse([cx - coil_r, cy - coil_r * 0.7, cx + coil_r, cy + coil_r * 0.7], outline=(195, 205, 208, 220), width=1)


def draw_jungle_scatter(draw: ImageDraw.ImageDraw, proj: IsoProjector, kind: str, x: int, y: int, z: float, seed: int) -> None:
    """Draw deterministic isometric tropical vegetation or concertina obstacles."""
    rng = cell_rng(seed, x, y, 71)
    jx = x + 0.5 + float(rng.uniform(-0.18, 0.18))
    jy = y + 0.5 + float(rng.uniform(-0.18, 0.18))
    bx, by = proj.project(jx, jy, z)

    if kind == "concertina":
        p0 = proj.project(x + 0.12, y + 0.5, z)
        p1 = proj.project(x + 0.88, y + 0.5, z)
        draw_shadow_ellipse(draw, (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5 + 2, proj.tw * 0.36, proj.th * 0.25, alpha=75)
        draw.line([p0[0], p0[1], p0[0] - 3, p0[1] - 9], fill=(82, 62, 42, 230), width=2)
        draw.line([p1[0], p1[1], p1[0] + 3, p1[1] - 9], fill=(82, 62, 42, 230), width=2)
        draw.line([p0[0], p0[1], p1[0], p1[1]], fill=(72, 64, 54, 190), width=1)
        cr = max(3.5, proj.tw * 0.10)
        for k in range(5):
            f = (k + 0.5) / 5.0
            cx = p0[0] + (p1[0] - p0[0]) * f
            cy = p0[1] + (p1[1] - p0[1]) * f - cr * 0.45
            draw.ellipse([cx - cr, cy - cr * 0.75, cx + cr, cy + cr * 0.75], outline=(112, 118, 112, 185), width=1)
        return

    if kind == "rock":
        rr = proj.tw * float(rng.uniform(0.22, 0.34))
        draw_shadow_ellipse(draw, bx, by + rr * 0.15, rr * 1.25, rr * 0.68, alpha=100)
        poly = [
            (bx - rr, by),
            (bx - rr * 0.6, by - rr * 0.85),
            (bx + rr * 0.3, by - rr * 0.95),
            (bx + rr, by - rr * 0.2),
            (bx + rr * 0.5, by + rr * 0.22),
        ]
        draw.polygon(poly, fill=(94, 102, 92, 255), outline=(44, 52, 42, 230))
        # Moss patch on top
        draw.polygon([(bx - rr * 0.5, by - rr * 0.72), (bx + rr * 0.25, by - rr * 0.85), (bx + rr * 0.55, by - rr * 0.42)], fill=(68, 114, 56, 230))
        return

    if kind == "fern":
        r = proj.tw * float(rng.uniform(0.30, 0.44))
        draw_shadow_ellipse(draw, bx, by, r * 0.95, r * 0.52, alpha=95)
        n_leaves = 7
        for i in range(n_leaves):
            ang = (2.0 * math.pi * i / n_leaves) + float(rng.uniform(-0.2, 0.2))
            lx = bx + math.cos(ang) * r
            ly = by + math.sin(ang) * r * 0.55 - r * 0.35
            col = (52 + (i % 3) * 16, 116 + (i % 2) * 24, 44, 245)
            draw.polygon([(bx, by - r * 0.15), ((bx + lx) * 0.5 - 4, (by + ly) * 0.5 - 6), (lx, ly), ((bx + lx) * 0.5 + 4, (by + ly) * 0.5 + 2)], fill=col)
        return

    if kind == "bamboo":
        r = proj.tw * 0.32
        draw_shadow_ellipse(draw, bx, by, r * 1.2, r * 0.65, alpha=105)
        for i in range(5):
            ox = float(rng.uniform(-0.18, 0.18)) * proj.tw
            h_px = proj.zh * float(rng.uniform(1.4, 2.2))
            tx = bx + ox + float(rng.uniform(-6, 6))
            ty = by - h_px
            draw.line([bx + ox, by, tx, ty], fill=(78, 124, 52, 255), width=3)
            # Bamboo foliage crown
            for lf in range(4):
                la = float(rng.uniform(0, 2 * math.pi))
                lr = proj.tw * float(rng.uniform(0.18, 0.32))
                draw.polygon([(tx, ty), (tx + math.cos(la) * lr, ty + math.sin(la) * lr * 0.55), (tx + math.cos(la + 0.3) * lr * 0.6, ty + math.sin(la + 0.3) * lr * 0.4)], fill=(58, 128, 48, 235))
        return

    # Palm tree (default tall tropical canopy)
    h_px = proj.zh * float(rng.uniform(1.7, 2.4))
    lean_x = float(rng.uniform(-0.25, 0.25)) * proj.tw
    tx, ty = bx + lean_x, by - h_px
    draw_shadow_ellipse(draw, bx + lean_x * 0.5, by + proj.th * 0.1, proj.tw * 0.55, proj.th * 0.48, alpha=100)
    # Curved trunk
    mid_x = bx + lean_x * 0.35
    mid_y = by - h_px * 0.55
    draw.line([(bx, by), (mid_x, mid_y), (tx, ty)], fill=(110, 84, 58, 255), width=max(4, int(proj.tw * 0.10)))
    # Radiating palm fronds
    n_fronds = 7
    for i in range(n_fronds):
        ang = 2.0 * math.pi * i / n_fronds + float(rng.uniform(-0.15, 0.15))
        fr = proj.tw * float(rng.uniform(0.45, 0.68))
        fx = tx + math.cos(ang) * fr
        fy = ty + math.sin(ang) * fr * 0.55 + fr * 0.22
        mx = tx + math.cos(ang) * fr * 0.52
        my = ty + math.sin(ang) * fr * 0.26 - fr * 0.12
        col = (46 + (i % 3) * 14, 114 + (i % 2) * 26, 40, 248)
        draw.polygon([(tx, ty), (mx - 5, my - 4), (fx, fy), (mx + 5, my + 4)], fill=col, outline=(28, 68, 24, 180))


def composite_png_sprite(
    canvas: Image.Image,
    sprite_img: Image.Image,
    anchor_x: float,
    anchor_y: float,
    target_width: int,
) -> None:
    """Composite an RGBA PNG sprite centered horizontally at anchor_x with base at anchor_y."""
    ratio = sprite_img.height / max(1, sprite_img.width)
    w = max(8, target_width)
    h = max(8, int(round(w * ratio)))
    resized = sprite_img.resize((w, h), Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(canvas, "RGBA")
    draw_shadow_ellipse(draw, anchor_x, anchor_y - h * 0.04, w * 0.42, w * 0.20, alpha=110)

    px = int(round(anchor_x - w * 0.5))
    py = int(round(anchor_y - h * 0.92))
    canvas.paste(resized, (px, py), resized)


# ---------------------------------------------------------------------------
# Post-processing (light emitters, atmospheric tint, vignette)
# ---------------------------------------------------------------------------

def apply_light_and_atmosphere(
    canvas: Image.Image,
    lights: List[Tuple[float, float, float, RGB, float]],
    theme: dict,
) -> Image.Image:
    """Add radial light glows and atmospheric color grading via NumPy."""
    arr = np.asarray(canvas, dtype=np.float32)
    H, W, _ = arr.shape

    if lights:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        for lx, ly, rad, col, intensity in lights:
            r2 = max(16.0, rad) ** 2
            x0 = max(0, int(lx - rad * 1.2))
            x1 = min(W, int(lx + rad * 1.2) + 1)
            y0 = max(0, int(ly - rad * 1.2))
            y1 = min(H, int(ly + rad * 1.2) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            d2 = (xx[y0:y1, x0:x1] - lx) ** 2 + ((yy[y0:y1, x0:x1] - ly) * 1.25) ** 2
            falloff = np.exp(-d2 / (0.28 * r2)) * intensity
            for c_idx in range(3):
                arr[y0:y1, x0:x1, c_idx] += falloff * col[c_idx]

    atm = theme.get("atmosphere", {})
    tint_rgb = np.array(hex_to_rgb(atm.get("ambient_tint", "#1a2e28")), dtype=np.float32)
    tint_str = float(atm.get("ambient_strength", 0.10))
    arr = arr * (1.0 - tint_str) + tint_rgb * tint_str

    vig = float(atm.get("vignette", 0.25))
    if vig > 0:
        yn = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
        xn = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
        mask = 1.0 - np.clip((xn ** 2 + yn ** 2) * 0.55 * vig, 0.0, 0.55)
        arr *= mask[:, :, None]

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


# ---------------------------------------------------------------------------
# Main map composition pipeline
# ---------------------------------------------------------------------------

def resolve_element_rule(el: dict, theme: dict) -> dict:
    """Match element label (substring) first, then element type."""
    el_cfg = theme.get("elements", {})
    lbl = str(el.get("label", "") or "").lower().strip()
    if lbl:
        for rule in el_cfg.get("by_label", []):
            if rule.get("match", "").lower() in lbl:
                return rule
    etype = str(el.get("type", "cover")).lower()
    return el_cfg.get("by_type", {}).get(etype, {"kind": etype})


def compute_active_compound_bbox(cols: int, rows: int, heights: List[List[float]], elements: List[dict]) -> Tuple[int, int, int, int]:
    """Compute bounding box of non-zero terrain and placed elements."""
    xs: List[int] = []
    ys: List[int] = []
    for y in range(rows):
        for x in range(cols):
            if float(heights[y][x]) != 0.0:
                xs.append(x)
                ys.append(y)
    for el in elements:
        for c in el.get("cells", []):
            xs.append(int(c["x"]))
            ys.append(int(c["y"]))
    if not xs:
        return (0, 0, cols - 1, rows - 1)
    return (min(xs), min(ys), max(xs), max(ys))


def bbox_dist(x: int, y: int, bbox: Tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = bbox
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return math.hypot(dx, dy)


def compose_map(
    input_json: Path,
    output_png: Path,
    theme_name: str,
    width: int,
    height: int,
    seed: int,
    grid_alpha: int,
) -> None:
    """Load map JSON + theme and compose the final battlemap PNG."""
    data = json.loads(input_json.read_text(encoding="utf-8"))
    cols = int(data["cols"])
    rows = int(data["rows"])
    heights: List[List[float]] = data["heights"]
    elements: List[dict] = data.get("elements", [])

    theme_dir = SKILL_ROOT / "assets" / theme_name
    theme_path = theme_dir / "theme.json"
    if not theme_path.exists():
        raise FileNotFoundError(f"Theme not found: {theme_path}")
    theme = json.loads(theme_path.read_text(encoding="utf-8"))

    tex_bank = load_theme_textures(theme, theme_dir)
    sprite_cache: Dict[str, Optional[Image.Image]] = {}

    def get_sprite(rel: Optional[str]) -> Optional[Image.Image]:
        if not rel:
            return None
        if rel not in sprite_cache:
            p = theme_dir / rel
            sprite_cache[rel] = Image.open(p).convert("RGBA") if p.exists() else None
        return sprite_cache[rel]

    flat_h = [float(heights[y][x]) for y in range(rows) for x in range(cols)]
    slab_base = min(0.0, min(flat_h)) - 0.65

    th_ratio, zh_ratio = 0.50, 0.55
    bmin_x, bmin_y, bmax_x, bmax_y = compute_bounds(cols, rows, heights, elements, slab_base, th_ratio, zh_ratio)
    span_x = max(1e-6, bmax_x - bmin_x)
    span_y = max(1e-6, bmax_y - bmin_y)
    margin = 0.06
    tw = min(width * (1.0 - 2.0 * margin) / span_x, height * (1.0 - 2.0 * margin) / span_y)
    proj = IsoProjector(
        tw,
        tw * th_ratio,
        tw * zh_ratio,
        (width - span_x * tw) * 0.5 - bmin_x * tw,
        (height - span_y * tw) * 0.5 - bmin_y * tw,
    )

    # Index elements per cell & precompute glass orientation
    cell_elements: Dict[Tuple[int, int], List[dict]] = {}
    occupied: Set[Tuple[int, int]] = set()
    glass_cells: Set[Tuple[int, int]] = set()
    for el in elements:
        for c in el.get("cells", []):
            key = (int(c["x"]), int(c["y"]))
            cell_elements.setdefault(key, []).append(el)
            occupied.add(key)
            if str(el.get("type", "")).lower() == "glass":
                glass_cells.add(key)

    comp_bbox = compute_active_compound_bbox(cols, rows, heights, elements)
    outer_cfg = theme.get("outer_perimeter", {})
    outer_enabled = bool(outer_cfg.get("enabled", False))
    fire_lane_r = float(outer_cfg.get("fire_lane_radius", 3.0))
    concertina_r = float(outer_cfg.get("concertina_ring_radius", 3.0))
    jungle_density = float(outer_cfg.get("jungle_density", 0.42))
    scatter_items = outer_cfg.get("scatter", [])
    scatter_weights = np.array([float(s.get("weight", 1.0)) for s in scatter_items], dtype=np.float64)
    if scatter_weights.sum() > 0:
        scatter_weights /= scatter_weights.sum()

    bg_color = hex_to_rgb(theme.get("atmosphere", {}).get("background", "#121a18"))
    grid_rgb = hex_to_rgb(theme.get("atmosphere", {}).get("grid_color", "#1e2420"))
    grid_outline: Optional[RGBA] = (*grid_rgb, grid_alpha) if grid_alpha > 0 else None

    canvas = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(canvas, "RGBA")
    lights: List[Tuple[float, float, float, RGB, float]] = []

    # Painter's algorithm: North->South (y ascending), East->West (x descending)
    for y in range(rows):
        for x in range(cols - 1, -1, -1):
            hz = float(heights[y][x])
            d_comp = bbox_dist(x, y, comp_bbox)
            is_outer = outer_enabled and hz == 0.0 and (x, y) not in occupied and d_comp > 0.0

            # 1. Determine ground & cliff textures
            if hz < 0:
                top_kind, side_kind = "water", "cliff"
            elif hz > 0:
                top_kind, side_kind = "elevated", "cliff"
            elif is_outer:
                top_kind = "outer_firelane" if d_comp <= fire_lane_r else "outer_jungle"
                side_kind = "cutaway_soil" if (x == 0 or y == rows - 1) else "cliff"
            else:
                top_kind = "compound_ground"
                side_kind = "cutaway_soil" if (x == 0 or y == rows - 1) else "cliff"

            draw_textured_prism(canvas, proj, tex_bank, x, x + 1, y, y + 1, slab_base, hz, top_kind, side_kind, grid_outline)

            # Pool ladder & moss coping inside sunken basin
            if hz < 0 and x == comp_bbox[2] and y == comp_bbox[1] + 1:
                lx0, ly0 = proj.project(x + 0.92, y + 0.35, 0.0)
                lx1, ly1 = proj.project(x + 0.92, y + 0.35, hz + 0.1)
                draw = ImageDraw.Draw(canvas, "RGBA")
                draw.line([lx0, ly0, lx1, ly1], fill=(170, 178, 175, 240), width=2)
                draw.line([lx0 + 6, ly0 + 3, lx1 + 6, ly1 + 3], fill=(170, 178, 175, 240), width=2)

            # 2. Outer perimeter scatter (concertina + tropical jungle)
            if is_outer:
                draw = ImageDraw.Draw(canvas, "RGBA")
                if abs(d_comp - concertina_r) <= 0.55 and (x + y) % 2 == 0:
                    draw_jungle_scatter(draw, proj, "concertina", x, y, hz, seed)
                elif d_comp > fire_lane_r and scatter_items:
                    rng = cell_rng(seed, x, y, 5)
                    if float(rng.random()) < jungle_density:
                        choice_idx = int(rng.choice(len(scatter_items), p=scatter_weights))
                        chosen = scatter_items[choice_idx]
                        png_sp = get_sprite(chosen.get("sprite"))
                        if png_sp is not None:
                            ax, ay = proj.project(x + 0.5, y + 0.5, hz)
                            composite_png_sprite(canvas, png_sp, ax, ay, int(round(tw * float(chosen.get("scale", 1.5)))))
                        else:
                            draw_jungle_scatter(draw, proj, chosen["kind"], x, y, hz, seed)

            # 3. Render placed elements at (x, y)
            items = cell_elements.get((x, y))
            if not items:
                continue

            ordered = sorted(items, key=lambda el: 0 if el.get("type") == "zone" else (2 if el.get("type") == "glass" else 1))
            for el in ordered:
                etype = str(el.get("type", "cover")).lower()
                eh = float(el.get("height", 0) or 0)
                rule = resolve_element_rule(el, theme)
                kind = rule.get("kind", etype)
                draw = ImageDraw.Draw(canvas, "RGBA")

                if "light" in rule:
                    lc = rule["light"]
                    lz = hz + float(lc.get("height_offset", eh))
                    lx, ly = proj.project(x + 0.5, y + 0.5, lz)
                    lights.append((lx, ly, tw * float(lc.get("radius", 2.0)), hex_to_rgb(lc["color"]), float(lc.get("intensity", 0.5))))

                if etype == "zone":
                    if hz >= 0:
                        draw.polygon(
                            [proj.project(x, y, hz), proj.project(x + 1, y, hz), proj.project(x + 1, y + 1, hz), proj.project(x, y + 1, hz)],
                            fill=(52, 130, 125, 85),
                        )
                    continue

                if etype == "wall":
                    draw_textured_prism(canvas, proj, tex_bank, x, x + 1, y, y + 1, hz, hz + eh, "wall_cap", "wall", (*grid_rgb, 90))
                    continue

                if etype == "glass":
                    orient = "ns" if ((x, y - 1) in glass_cells or (x, y + 1) in glass_cells) else "ew"
                    draw_wire_fence_cell(draw, proj, x, y, hz, max(0.5, eh), orient)
                    continue

                # Sprite-based props (check AI PNG first, then procedural fallback)
                png_sp = get_sprite(rule.get("sprite"))
                if png_sp is not None:
                    ax, ay = proj.project(x + 0.5, y + 0.5, hz)
                    composite_png_sprite(canvas, png_sp, ax, ay, int(round(tw * float(rule.get("scale", 1.2)))))
                elif kind == "brazier":
                    draw_brazier_prop(draw, proj, x, y, hz)
                elif kind == "turret":
                    draw_turret_prop(draw, proj, x, y, hz, max(1.0, eh))
                else:
                    draw_military_cover_prop(draw, proj, x, y, hz, seed)

    final_img = apply_light_and_atmosphere(canvas, lights, theme)
    output_png.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_png, format="PNG")
    print(f"Composed battlemap: {output_png} ({width}x{height}) | Grid: {cols}x{rows} | Compound bbox: {comp_bbox}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compose a 2.5D isometric battlemap with exact tile/sprite geometry.")
    parser.add_argument("input_json", type=Path, help="Input map-editor JSON path")
    parser.add_argument("output_png", type=Path, help="Output PNG path")
    parser.add_argument("--theme", type=str, default="jungle_vietnam", help="Theme directory name under assets/ (default: jungle_vietnam)")
    parser.add_argument("--width", type=int, default=1920, help="Output width (default: 1920)")
    parser.add_argument("--height", type=int, default=1080, help="Output height (default: 1080)")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic scatter seed (default: 42)")
    parser.add_argument("--grid-alpha", type=int, default=45, help="Grid seam alpha 0..255 (default: 45)")
    args = parser.parse_args()
    compose_map(args.input_json, args.output_png, args.theme, args.width, args.height, args.seed, args.grid_alpha)


if __name__ == "__main__":
    main()

"""Extract a clean RGBA sprite with transparent background from an isolated AI prop image.

Uses border-connected flood-fill (BFS) so interior colors matching the background
are preserved, followed by 1px edge defringing and tight alpha cropping.

Usage:
    python extract_sprite.py <input_image> <output.png> [--tolerance 32] [--padding 4]
"""

from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image


def estimate_border_color(rgb: np.ndarray) -> np.ndarray:
    """Estimate background RGB from the median of the outer 2px border."""
    top = rgb[:2, :, :].reshape(-1, 3)
    bot = rgb[-2:, :, :].reshape(-1, 3)
    left = rgb[:, :2, :].reshape(-1, 3)
    right = rgb[:, -2:, :].reshape(-1, 3)
    border = np.concatenate([top, bot, left, right], axis=0)
    return np.median(border, axis=0)


def parse_bg_arg(bg_arg: str, rgb: np.ndarray) -> np.ndarray:
    """Resolve background color from 'auto', 'white', 'black', or '#rrggbb'."""
    val = bg_arg.strip().lower()
    if val == "auto":
        return estimate_border_color(rgb)
    if val == "white":
        return np.array([255.0, 255.0, 255.0])
    if val == "black":
        return np.array([0.0, 0.0, 0.0])
    s = val.lstrip("#")
    if len(s) == 6:
        return np.array([int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)], dtype=float)
    raise ValueError(f"Invalid --bg value: {bg_arg}")


def flood_fill_background(rgb: np.ndarray, bg_color: np.ndarray, tolerance: float) -> np.ndarray:
    """Return boolean mask of exterior pixels connected to borders within color distance."""
    h, w, _ = rgb.shape
    diff = np.linalg.norm(rgb.astype(np.float32) - bg_color.astype(np.float32), axis=2)
    candidate = diff <= tolerance

    visited = np.zeros((h, w), dtype=bool)
    queue: deque[Tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))

    while queue:
        cy, cx = queue.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and candidate[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    return visited


def extract_sprite(
    input_path: Path,
    output_path: Path,
    tolerance: float = 32.0,
    padding: int = 4,
    bg_arg: str = "auto",
) -> None:
    """Remove exterior background, defringe edges, crop tightly, and save RGBA PNG."""
    img = Image.open(input_path).convert("RGBA")
    arr = np.array(img)
    rgb = arr[:, :, :3]
    orig_alpha = arr[:, :, 3]

    bg_color = parse_bg_arg(bg_arg, rgb)
    bg_mask = flood_fill_background(rgb, bg_color, tolerance)

    alpha = orig_alpha.astype(np.float32)
    alpha[bg_mask] = 0.0

    # Soften 1px fringe adjacent to removed background
    h, w = bg_mask.shape
    adj_bg = np.zeros_like(bg_mask)
    adj_bg[1:, :] |= bg_mask[:-1, :]
    adj_bg[:-1, :] |= bg_mask[1:, :]
    adj_bg[:, 1:] |= bg_mask[:, :-1]
    adj_bg[:, :-1] |= bg_mask[:, 1:]
    fringe = adj_bg & (~bg_mask) & (alpha > 0)

    dist = np.linalg.norm(rgb.astype(np.float32) - bg_color.astype(np.float32), axis=2)
    soft_band = tolerance * 1.45
    fringe_factor = np.clip((dist - tolerance * 0.7) / max(1.0, soft_band - tolerance * 0.7), 0.15, 1.0)
    alpha[fringe] *= fringe_factor[fringe]

    arr[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)

    ys, xs = np.where(arr[:, :, 3] > 8)
    if len(xs) == 0 or len(ys) == 0:
        raise RuntimeError(f"All pixels were removed as background in {input_path}; try lowering --tolerance.")

    y0 = max(0, int(ys.min()) - padding)
    y1 = min(h, int(ys.max()) + 1 + padding)
    x0 = max(0, int(xs.min()) - padding)
    x1 = min(w, int(xs.max()) + 1 + padding)

    cropped = Image.fromarray(arr[y0:y1, x0:x1], mode="RGBA")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(output_path, format="PNG")
    print(f"Extracted sprite: {output_path} ({cropped.width}x{cropped.height})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract a transparent RGBA sprite from an isolated prop image.")
    parser.add_argument("input_image", type=Path, help="Input PNG/JPG image")
    parser.add_argument("output_png", type=Path, help="Output transparent PNG path")
    parser.add_argument("--tolerance", type=float, default=32.0, help="Background color distance tolerance (default: 32)")
    parser.add_argument("--padding", type=int, default=4, help="Crop padding in pixels (default: 4)")
    parser.add_argument("--bg", type=str, default="auto", help="Background color: auto, white, black, or #rrggbb")
    args = parser.parse_args()
    extract_sprite(args.input_image, args.output_png, args.tolerance, args.padding, args.bg)


if __name__ == "__main__":
    main()

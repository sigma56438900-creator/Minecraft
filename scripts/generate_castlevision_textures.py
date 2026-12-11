#!/usr/bin/env python3
"""Generate original, seamless 64x64 medieval-style textures for CastleVision.

Uses only the Python standard library so the GitHub Actions build needs no
additional image packages. The PNGs replace matching vanilla Bedrock texture
paths; they are not shader binaries or PBR materials.
"""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

OUT = Path("resource_packs/CastleVision/textures/blocks")
SIZE = 64


def noise(x: int, y: int, seed: int) -> int:
    value = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    value = ((value ^ (value >> 13)) * 1274126177) & 0xFFFFFFFF
    value ^= value >> 16
    return value & 255


def shade(rgb: tuple[int, int, int], amount: int) -> tuple[int, int, int]:
    return tuple(max(0, min(255, channel + amount)) for channel in rgb)


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def save_png(path: Path, pixels: list[list[tuple[int, int, int]]]) -> None:
    raw = b"".join(b"\x00" + bytes(channel for pixel in row for channel in pixel) for row in pixels)
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    payload = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
    payload += png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def masonry(base: tuple[int, int, int], mortar: tuple[int, int, int],
            tile_w: int, tile_h: int, seed: int, variation: int = 12) -> list[list[tuple[int, int, int]]]:
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            row_index = y // tile_h
            local_x = (x + (tile_w // 2 if row_index % 2 else 0)) % tile_w
            local_y = y % tile_h
            if local_x < 2 or local_y < 2:
                color = shade(mortar, (noise(x, y, seed) % 5) - 2)
            else:
                edge = 0
                if local_y == 2 or local_x == 2:
                    edge += 7
                if local_y == tile_h - 1 or local_x == tile_w - 1:
                    edge -= 8
                n = (noise(x, y, seed) % (variation * 2 + 1)) - variation
                color = shade(base, edge + n)
            row.append(color)
        rows.append(row)
    return rows


def cobblestone() -> list[list[tuple[int, int, int]]]:
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            cx = (x % 16) - 7.5
            cy = (y % 16) - 7.5
            # Offset neighboring stones to create irregular, rounded joints.
            dx = cx + ((y // 16) % 2) * 1.8
            radius = math.sqrt(dx * dx + cy * cy)
            if radius > 7.0 or (noise(x // 2, y // 2, 41) % 31 == 0):
                color = (54, 57, 59)
            else:
                n = (noise(x, y, 42) % 25) - 12
                bevel = 8 if radius < 5.2 else -5
                color = shade((119, 123, 123), n + bevel)
            row.append(color)
        rows.append(row)
    return rows


def oak_planks() -> list[list[tuple[int, int, int]]]:
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            board_x = x % 16
            n = (noise(x, y, 73) % 17) - 8
            grain = 5 if noise(x // 2, y, 74) % 13 == 0 else 0
            if board_x <= 1:
                color = (86, 55, 31)
            elif board_x == 2:
                color = (173, 119, 68)
            else:
                color = shade((157, 105, 58), n + grain)
            # Fine, lengthwise grain lines.
            if board_x in (6, 11) and noise(x, y // 3, 75) % 4 == 0:
                color = shade(color, -9)
            row.append(color)
        rows.append(row)
    return rows


def grass_top() -> list[list[tuple[int, int, int]]]:
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            n = (noise(x, y, 91) % 31) - 15
            color = shade((76, 133, 55), n)
            if noise(x, y, 92) % 29 == 0:
                color = shade(color, 18)
            row.append(color)
        rows.append(row)
    return rows


def grass_side() -> list[list[tuple[int, int, int]]]:
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            edge = 8 + ((noise(x, 0, 101) % 7) - 3)
            if y < edge:
                color = shade((77, 132, 53), (noise(x, y, 102) % 25) - 12)
            elif y < edge + 3:
                color = shade((87, 91, 48), (noise(x, y, 103) % 17) - 8)
            else:
                color = shade((119, 83, 54), (noise(x, y, 104) % 25) - 12)
                if noise(x, y, 105) % 37 == 0:
                    color = shade(color, 18)
            row.append(color)
        rows.append(row)
    return rows


def smooth_stone() -> list[list[tuple[int, int, int]]]:
    return [[shade((145, 148, 147), (noise(x, y, 111) % 13) - 6)
             for x in range(SIZE)] for y in range(SIZE)]


def main() -> None:
    textures = {
        "stone.png": masonry((126, 129, 128), (58, 61, 62), 32, 16, 11, 13),
        "cobblestone.png": cobblestone(),
        "stonebrick.png": masonry((139, 141, 139), (61, 64, 64), 32, 16, 21, 10),
        "deepslate_tiles.png": masonry((69, 76, 81), (32, 37, 41), 16, 16, 31, 8),
        "polished_blackstone_bricks.png": masonry((54, 59, 66), (24, 28, 33), 32, 16, 51, 8),
        "bricks.png": masonry((151, 83, 65), (72, 49, 43), 16, 16, 61, 12),
        "planks_oak.png": oak_planks(),
        "grass_top.png": grass_top(),
        "grass_side.png": grass_side(),
        "smooth_stone.png": smooth_stone(),
    }
    for filename, pixels in textures.items():
        save_png(OUT / filename, pixels)
        print(f"Generated {OUT / filename}: {SIZE}x{SIZE}")
    if len({(OUT / name).read_bytes() for name in textures}) != len(textures):
        raise RuntimeError("Generated CastleVision textures are not all unique")


if __name__ == "__main__":
    main()

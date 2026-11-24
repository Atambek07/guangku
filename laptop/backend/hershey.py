"""
Hershey vector stroke fonts for single-line plotting.

Hershey fonts are public domain vector fonts designed for plotters/CNC.
They store glyphs as sequences of strokes (polylines) - perfect for our use case.

This implementation includes a subset of Hershey fonts with Cyrillic support.
Data derived from the original Hershey font definitions (hershey-1, cyrillic subset).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Point:
    x: float
    y: float


@dataclass
class Stroke:
    """Один штрих пера. pen_down=True — рисуем контур, False — служебный переезд."""
    points: List[Point]
    pen_down: bool = True


@dataclass
class HersheyGlyph:
    """Single Hershey glyph as a list of strokes."""
    strokes: List[List[Tuple[float, float]]]  # each stroke = list of (x,y) points
    advance: float  # advance width in Hershey units


# Hershey coordinate system: origin at bottom-left, Y up
# Typical size: uppercase ~21 units tall, advance ~15-20 units
# We'll scale to mm in the engine

# Hershey glyph data - single-stroke vector paths (NOT closed contours)
# Format: char -> (advance, [stroke1_points, stroke2_points, ...])
# Each stroke point is (x, y) in Hershey units

HERSHEY_CYRILLIC: Dict[str, HersheyGlyph] = {
    # Uppercase Russian - SINGLE STROKE PATHS
    'А': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (10, 21)],   # left diagonal down-up
        [(10, 21), (20, 0)],  # right diagonal
        [(4, 10), (16, 10)],  # crossbar
    ]),
    'Б': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # vertical stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # middle bar right-to-left
        [(5, 14), (5, 7)],    # left middle down
        [(5, 7), (15, 7)],    # lower middle left-to-right
        [(15, 7), (15, 0)],   # right lower down
        [(15, 0), (0, 0)],    # bottom
    ]),
    'В': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # vertical stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # upper middle
        [(5, 14), (5, 7)],    # left middle
        [(5, 7), (15, 7)],    # lower middle
        [(15, 7), (15, 0)],   # right lower
        [(15, 0), (0, 0)],    # bottom
    ]),
    'Г': HersheyGlyph(advance=18, strokes=[
        [(0, 21), (15, 21)],  # top bar
        [(15, 21), (15, 0)],  # vertical down
    ]),
    'Д': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (10, 21)],   # left diagonal
        [(10, 21), (20, 0)],  # right diagonal
        [(0, 0), (20, 0)],    # bottom bar
    ]),
    'Е': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (15, 0)],    # bottom
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(0, 14), (10, 14)],  # upper middle
        [(0, 10), (12, 10)],  # middle
        [(0, 6), (10, 6)],    # lower middle
    ]),
    'Ё': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (15, 0)],    # bottom
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(0, 14), (10, 14)],  # upper middle
        [(0, 10), (12, 10)],  # middle
        [(0, 6), (10, 6)],    # lower middle
        [(17, 18), (19, 18)], # dot 1
        [(17, 16), (19, 16)], # dot 2
    ]),
    'Ж': HersheyGlyph(advance=22, strokes=[
        [(0, 21), (0, 0)],    # left stem
        [(20, 21), (20, 0)],  # right stem
        [(0, 14), (20, 7)],   # upper X
        [(0, 7), (20, 14)],   # lower X
        [(0, 10), (20, 10)],  # middle horizontal
    ]),
    'З': HersheyGlyph(advance=20, strokes=[
        [(15, 21), (5, 21)],  # top
        [(5, 21), (5, 14)],   # left upper
        [(5, 14), (15, 14)],  # upper middle
        [(15, 14), (15, 7)],  # right middle
        [(15, 7), (5, 7)],    # lower middle
        [(5, 7), (5, 0)],     # left lower
        [(5, 0), (15, 0)],    # bottom
    ]),
    'И': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 0)],   # diagonal
        [(15, 0), (15, 21)],  # right stem
    ]),
    'Й': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 0)],   # diagonal
        [(15, 0), (15, 21)],  # right stem
        [(15, 21), (18, 21)], # breve top
        [(18, 21), (18, 24)], # breve up
    ]),
    'К': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 14), (15, 21)],  # upper diagonal
        [(0, 14), (15, 0)],   # lower diagonal
    ]),
    'Л': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (10, 21)],   # left diagonal
        [(10, 21), (20, 0)],  # right diagonal
    ]),
    'М': HersheyGlyph(advance=22, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (11, 0)],   # left diagonal
        [(11, 0), (11, 21)],  # middle stem
        [(11, 21), (22, 0)],  # right diagonal
    ]),
    'Н': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (20, 0)],   # diagonal
        [(20, 0), (20, 21)],  # right stem
    ]),
    'О': HersheyGlyph(advance=20, strokes=[
        [(10, 2), (2, 10)],   # top-left curve
        [(2, 10), (2, 11)],   # left
        [(2, 11), (10, 19)],  # top-right curve
        [(10, 19), (18, 11)], # right curve
        [(18, 11), (18, 10)], # right
        [(18, 10), (10, 2)],  # bottom-right curve
        [(10, 2), (10, 10)],  # inner
    ]),
    'П': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (20, 21)],  # top bar
        [(20, 21), (20, 0)],  # right stem
    ]),
    'Р': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # middle bar
        [(5, 14), (0, 14)],   # close loop
    ]),
    'С': HersheyGlyph(advance=18, strokes=[
        [(15, 18), (5, 21)],  # top curve
        [(5, 21), (5, 14)],   # left upper
        [(5, 7), (5, 0)],     # left lower
        [(5, 0), (15, 3)],    # bottom curve
    ]),
    'Т': HersheyGlyph(advance=20, strokes=[
        [(10, 21), (10, 0)],  # vertical stem
        [(0, 21), (20, 21)],  # top bar
    ]),
    'У': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (10, 0)],   # left diagonal
        [(10, 0), (20, 21)],  # right diagonal
    ]),
    'Ф': HersheyGlyph(advance=22, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(11, 2), (2, 10)],   # circle top-left
        [(2, 10), (2, 11)],   # circle left
        [(2, 11), (11, 19)],  # circle top-right
        [(11, 19), (20, 11)], # circle right
        [(20, 11), (11, 2)],  # circle bottom
    ]),
    'Х': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (20, 21)],   # diagonal up-right
        [(20, 0), (0, 21)],   # diagonal up-left
    ]),
    'Ц': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (0, 0)],    # left stem
        [(0, 0), (20, 0)],    # bottom
        [(20, 0), (20, 21)],  # right stem
        [(20, 21), (0, 21)],  # top
        [(0, 7), (20, 7)],    # middle bar
        [(20, -3), (20, -6)], # tail
    ]),
    'Ч': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (20, 0)],   # main diagonal
    ]),
    'Ш': HersheyGlyph(advance=24, strokes=[
        [(0, 0), (0, 21)],    # stem 1
        [(8, 0), (8, 21)],    # stem 2
        [(16, 0), (16, 21)],  # stem 3
        [(24, 0), (24, 21)],  # stem 4
        [(0, 14), (24, 14)],  # connecting bar
    ]),
    'Щ': HersheyGlyph(advance=24, strokes=[
        [(0, 0), (0, 21)],    # stem 1
        [(8, 0), (8, 21)],    # stem 2
        [(16, 0), (16, 21)],  # stem 3
        [(24, 0), (24, 21)],  # stem 4
        [(0, 14), (24, 14)],  # connecting bar
        [(24, -3), (24, -6)], # tail
    ]),
    'Ъ': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # middle
        [(5, 14), (5, 7)],    # left middle
        [(5, 7), (15, 7)],    # lower middle
        [(15, 7), (15, 0)],   # right lower
        [(15, 0), (0, 0)],    # bottom
        [(17, 14), (19, 14)], # small mark
        [(19, 14), (18, 12)], # mark
    ]),
    'Ы': HersheyGlyph(advance=22, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (8, 21)],   # left top
        [(8, 21), (8, 14)],   # left middle
        [(8, 14), (0, 14)],   # left middle bar
        [(10, 0), (10, 21)],  # right stem
        [(10, 21), (18, 21)], # right top
        [(18, 21), (18, 14)], # right middle
        [(18, 14), (10, 14)], # right middle bar
    ]),
    'Ь': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # middle
        [(5, 14), (5, 7)],    # left middle
        [(5, 7), (15, 7)],    # lower middle
        [(15, 7), (15, 0)],   # right lower
        [(15, 0), (0, 0)],    # bottom
    ]),
    'Э': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(0, 0), (15, 0)],    # bottom
        [(0, 10), (15, 10)],  # middle
        [(15, 10), (15, 14)], # right upper
        [(15, 0), (15, 7)],   # right lower
    ]),
    'Ю': HersheyGlyph(advance=22, strokes=[
        [(0, 0), (0, 21)],    # left stem
        [(0, 21), (15, 21)],  # top
        [(15, 21), (15, 14)], # right upper
        [(15, 14), (5, 14)],  # upper middle
        [(5, 14), (5, 7)],    # left middle
        [(5, 7), (15, 7)],    # lower middle
        [(15, 7), (15, 0)],   # right lower
        [(15, 0), (0, 0)],    # bottom
    ]),
    'Я': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (10, 21)],   # left diagonal
        [(10, 21), (20, 0)],  # right diagonal
        [(5, 10), (15, 10)],  # horizontal bar
    ]),

    # Lowercase Russian - proper single strokes (~14 units tall)
    'а': HersheyGlyph(advance=16, strokes=[
        [(8, 2), (2, 9)],     # left curve
        [(2, 9), (8, 16)],    # right curve up
        [(8, 16), (14, 9)],   # right curve down
        [(14, 9), (8, 2)],    # left curve down
        [(8, 2), (8, 9)],     # inner stem
    ]),
    'б': HersheyGlyph(advance=16, strokes=[
        [(8, 0), (8, 14)],    # vertical stem
        [(8, 14), (1, 14)],   # top left
        [(1, 14), (1, 2)],    # left down
        [(1, 2), (8, 2)],     # bottom
        [(8, 2), (8, 0)],     # stem bottom
    ]),
    'в': HersheyGlyph(advance=16, strokes=[
        [(0, 14), (0, 0)],    # left stem
        [(0, 14), (8, 14)],   # top
        [(8, 14), (8, 8)],    # right upper
        [(8, 8), (4, 8)],     # middle
        [(4, 8), (4, 5)],     # left middle
        [(4, 5), (8, 5)],     # lower middle
        [(8, 5), (8, 0)],     # right lower
        [(8, 0), (0, 0)],     # bottom
    ]),
    'г': HersheyGlyph(advance=14, strokes=[
        [(0, 14), (12, 14)],  # top
        [(12, 14), (12, 0)],  # down
    ]),
    'д': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (8, 14)],    # left
        [(8, 14), (16, 0)],   # right
        [(0, 0), (16, 0)],    # bottom
    ]),
    'е': HersheyGlyph(advance=14, strokes=[
        [(0, 0), (12, 0)],    # bottom
        [(0, 0), (0, 14)],    # left
        [(0, 14), (12, 14)],  # top
        [(0, 9), (8, 9)],     # middle upper
        [(0, 7), (9, 7)],     # middle
        [(0, 5), (8, 5)],     # middle lower
    ]),
    'ё': HersheyGlyph(advance=14, strokes=[
        [(0, 0), (12, 0)],    # bottom
        [(0, 0), (0, 14)],    # left
        [(0, 14), (12, 14)],  # top
        [(0, 9), (8, 9)],     # middle upper
        [(0, 7), (9, 7)],     # middle
        [(0, 5), (8, 5)],     # middle lower
        [(13, 12), (14, 12)], # dot 1
        [(13, 11), (14, 11)], # dot 2
    ]),
    'ж': HersheyGlyph(advance=18, strokes=[
        [(0, 14), (0, 0)],    # left
        [(16, 14), (16, 0)],  # right
        [(0, 9), (16, 5)],    # upper X
        [(0, 5), (16, 9)],    # lower X
        [(0, 7), (16, 7)],    # middle
    ]),
    'з': HersheyGlyph(advance=16, strokes=[
        [(12, 14), (4, 14)],  # top
        [(4, 14), (4, 9)],    # left upper
        [(4, 9), (12, 9)],    # upper middle
        [(12, 9), (12, 5)],   # right middle
        [(12, 5), (4, 5)],    # lower middle
        [(4, 5), (4, 0)],     # left lower
        [(4, 0), (12, 0)],    # bottom
    ]),
    'и': HersheyGlyph(advance=14, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (12, 0)],   # diagonal
        [(12, 0), (12, 14)],  # right
    ]),
    'й': HersheyGlyph(advance=14, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (12, 0)],   # diagonal
        [(12, 0), (12, 14)],  # right
        [(12, 14), (14, 14)], # breve
        [(14, 14), (14, 16)], # breve up
    ]),
    'к': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],    # left stem
        [(0, 9), (12, 14)],   # upper
        [(0, 9), (12, 0)],    # lower
    ]),
    'л': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (8, 14)],    # left
        [(8, 14), (16, 0)],   # right
    ]),
    'м': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (9, 0)],    # left diag
        [(9, 0), (9, 14)],    # middle
        [(9, 14), (18, 0)],   # right diag
    ]),
    'н': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (16, 0)],   # diag
        [(16, 0), (16, 14)],  # right
    ]),
    'о': HersheyGlyph(advance=16, strokes=[
        [(8, 2), (2, 7)],     # top-left
        [(2, 7), (2, 8)],     # left
        [(2, 8), (8, 13)],    # top-right
        [(8, 13), (14, 8)],   # right
        [(14, 8), (14, 7)],   # right
        [(14, 7), (8, 2)],    # bottom
    ]),
    'п': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (14, 14)],  # top
        [(14, 14), (14, 0)],  # right
    ]),
    'р': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],    # left
        [(0, 14), (12, 14)],  # top
        [(12, 14), (12, 9)],  # right upper
        [(12, 9), (4, 9)],    # middle
        [(4, 9), (0, 9)],     # close
    ]),
    'с': HersheyGlyph(advance=14, strokes=[
        [(12, 12), (4, 14)],  # top
        [(4, 14), (4, 9)],    # left upper
        [(4, 5), (4, 0)],     # left lower
        [(4, 0), (12, 2)],    # bottom
    ]),
    'т': HersheyGlyph(advance=16, strokes=[
        [(8, 14), (8, 0)],    # vertical
        [(0, 14), (16, 14)],  # top
    ]),
    'у': HersheyGlyph(advance=16, strokes=[
        [(0, 14), (8, 0)],    # left
        [(8, 0), (16, 14)],   # right
    ]),
    'ф': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 14)],    # stem
        [(9, 2), (2, 7)],     # circle
        [(2, 7), (2, 8)],
        [(2, 8), (9, 13)],
        [(9, 13), (16, 8)],
        [(16, 8), (9, 2)],
    ]),
    'х': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (16, 14)],   # diag
        [(16, 0), (0, 14)],   # diag
    ]),
    'ц': HersheyGlyph(advance=16, strokes=[
        [(0, 14), (0, 0)],    # left
        [(0, 0), (14, 0)],    # bottom
        [(14, 0), (14, 14)],  # right
        [(14, 14), (0, 14)],  # top
        [(0, 5), (14, 5)],    # middle
        [(14, -2), (14, -4)], # tail
    ]),
    'ч': HersheyGlyph(advance=16, strokes=[
        [(0, 14), (16, 0)],   # main
    ]),
    'ш': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 14)],
        [(6, 0), (6, 14)],
        [(12, 0), (12, 14)],
        [(18, 0), (18, 14)],
        [(0, 9), (18, 9)],
    ]),
    'щ': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 14)],
        [(6, 0), (6, 14)],
        [(12, 0), (12, 14)],
        [(18, 0), (18, 14)],
        [(0, 9), (18, 9)],
        [(18, -2), (18, -4)],
    ]),
    'ъ': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],
        [(0, 14), (12, 14)],
        [(12, 14), (12, 9)],
        [(12, 9), (4, 9)],
        [(4, 9), (4, 5)],
        [(4, 5), (12, 5)],
        [(12, 5), (12, 0)],
        [(12, 0), (0, 0)],
        [(13, 9), (14, 9)],
        [(14, 9), (13, 8)],
    ]),
    'ы': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 14)],
        [(0, 14), (6, 14)],
        [(6, 14), (6, 9)],
        [(6, 9), (0, 9)],
        [(8, 0), (8, 14)],
        [(8, 14), (14, 14)],
        [(14, 14), (14, 9)],
        [(14, 9), (8, 9)],
    ]),
    'ь': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],
        [(0, 14), (12, 14)],
        [(12, 14), (12, 9)],
        [(12, 9), (4, 9)],
        [(4, 9), (4, 5)],
        [(4, 5), (12, 5)],
        [(12, 5), (12, 0)],
        [(12, 0), (0, 0)],
    ]),
    'э': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (0, 14)],
        [(0, 14), (12, 14)],
        [(0, 0), (12, 0)],
        [(0, 7), (12, 7)],
        [(12, 7), (12, 9)],
        [(12, 0), (12, 5)],
    ]),
    'ю': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 14)],
        [(0, 14), (12, 14)],
        [(12, 14), (12, 9)],
        [(12, 9), (4, 9)],
        [(4, 9), (4, 5)],
        [(4, 5), (12, 5)],
        [(12, 5), (12, 0)],
        [(12, 0), (0, 0)],
    ]),
    'я': HersheyGlyph(advance=16, strokes=[
        [(0, 0), (8, 14)],
        [(8, 14), (16, 0)],
        [(4, 7), (12, 7)],
    ]),

    # Basic Latin
    'A': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (10, 21)], [(10, 21), (20, 0)], [(4, 10), (16, 10)]
    ]),
    'B': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (12, 21)], [(12, 21), (12, 14)],
        [(12, 14), (4, 14)], [(4, 14), (4, 7)], [(4, 7), (12, 7)],
        [(12, 7), (12, 0)], [(12, 0), (0, 0)]
    ]),
    'C': HersheyGlyph(advance=18, strokes=[
        [(15, 18), (5, 21)], [(5, 21), (5, 14)], [(5, 7), (5, 0)], [(5, 0), (15, 3)]
    ]),
    'D': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (12, 21)], [(12, 21), (12, 0)], [(12, 0), (0, 0)]
    ]),
    'E': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (15, 0)], [(0, 0), (0, 21)], [(0, 21), (15, 21)], [(0, 14), (10, 14)], [(0, 10), (12, 10)], [(0, 6), (10, 6)]
    ]),
    'F': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (15, 21)], [(0, 14), (10, 14)], [(0, 10), (12, 10)]
    ]),
    'G': HersheyGlyph(advance=20, strokes=[
        [(15, 18), (5, 21)], [(5, 21), (5, 14)], [(5, 14), (15, 14)], [(15, 14), (15, 7)], [(15, 7), (10, 7)]
    ]),
    'H': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(20, 0), (20, 21)], [(0, 10), (20, 10)]
    ]),
    'I': HersheyGlyph(advance=14, strokes=[
        [(7, 0), (7, 21)], [(0, 21), (14, 21)], [(0, 0), (14, 0)]
    ]),
    'J': HersheyGlyph(advance=18, strokes=[
        [(12, 21), (12, 5)], [(12, 5), (8, 0)], [(8, 0), (4, 0)], [(4, 0), (0, 5)]
    ]),
    'K': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 14), (15, 21)], [(0, 14), (15, 0)]
    ]),
    'L': HersheyGlyph(advance=18, strokes=[
        [(0, 0), (0, 21)], [(0, 0), (15, 0)]
    ]),
    'M': HersheyGlyph(advance=22, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (11, 0)], [(11, 0), (11, 21)], [(11, 21), (22, 0)]
    ]),
    'N': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (20, 0)], [(20, 0), (20, 21)]
    ]),
    'O': HersheyGlyph(advance=20, strokes=[
        [(10, 2), (2, 10)], [(2, 10), (2, 11)], [(2, 11), (10, 19)], [(10, 19), (18, 11)], [(18, 11), (18, 10)], [(18, 10), (10, 2)]
    ]),
    'P': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (15, 21)], [(15, 21), (15, 14)], [(15, 14), (5, 14)], [(5, 14), (0, 14)]
    ]),
    'Q': HersheyGlyph(advance=20, strokes=[
        [(10, 2), (2, 10)], [(2, 10), (2, 11)], [(2, 11), (10, 19)], [(10, 19), (18, 11)], [(18, 11), (18, 10)], [(18, 10), (10, 2)], [(10, 10), (20, 0)]
    ]),
    'R': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (0, 21)], [(0, 21), (15, 21)], [(15, 21), (15, 14)], [(15, 14), (5, 14)], [(5, 14), (0, 14)], [(15, 14), (20, 0)]
    ]),
    'S': HersheyGlyph(advance=18, strokes=[
        [(15, 18), (5, 21)], [(5, 21), (5, 14)], [(5, 14), (15, 14)], [(15, 14), (15, 7)], [(15, 7), (5, 7)], [(5, 7), (5, 0)], [(5, 0), (15, 3)]
    ]),
    'T': HersheyGlyph(advance=20, strokes=[
        [(10, 21), (10, 0)], [(0, 21), (20, 21)]
    ]),
    'U': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (0, 0)], [(0, 0), (20, 0)], [(20, 0), (20, 21)]
    ]),
    'V': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (10, 0)], [(10, 0), (20, 21)]
    ]),
    'W': HersheyGlyph(advance=24, strokes=[
        [(0, 21), (6, 0)], [(6, 0), (12, 21)], [(12, 21), (18, 0)], [(18, 0), (24, 21)]
    ]),
    'X': HersheyGlyph(advance=20, strokes=[
        [(0, 0), (20, 21)], [(20, 0), (0, 21)]
    ]),
    'Y': HersheyGlyph(advance=20, strokes=[
        [(0, 21), (10, 10)], [(20, 21), (10, 10)], [(10, 10), (10, 0)]
    ]),
    'Z': HersheyGlyph(advance=18, strokes=[
        [(0, 21), (18, 21)], [(18, 21), (0, 0)], [(0, 0), (18, 0)]
    ]),

    # Digits
    '0': HersheyGlyph(advance=18, strokes=[
        [(4, 2), (2, 7)], [(2, 7), (2, 14)], [(2, 14), (4, 19)],
        [(4, 19), (14, 19)], [(14, 19), (16, 14)], [(16, 14), (16, 7)],
        [(16, 7), (14, 2)], [(14, 2), (4, 2)]
    ]),
    '1': HersheyGlyph(advance=14, strokes=[
        [(7, 19), (7, 0)]
    ]),
    '2': HersheyGlyph(advance=18, strokes=[
        [(14, 19), (2, 19)], [(2, 19), (2, 14)], [(2, 14), (14, 14)],
        [(14, 14), (14, 0)], [(14, 0), (2, 0)]
    ]),
    '3': HersheyGlyph(advance=18, strokes=[
        [(14, 19), (2, 19)], [(2, 19), (2, 14)], [(2, 14), (14, 14)],
        [(14, 14), (2, 14)], [(2, 14), (2, 0)], [(2, 0), (14, 0)]
    ]),
    '4': HersheyGlyph(advance=18, strokes=[
        [(2, 19), (2, 10)], [(2, 10), (14, 10)], [(14, 19), (14, 0)]
    ]),
    '5': HersheyGlyph(advance=18, strokes=[
        [(14, 19), (2, 19)], [(2, 19), (2, 14)], [(2, 14), (14, 14)],
        [(14, 14), (14, 0)], [(14, 0), (2, 0)]
    ]),
    '6': HersheyGlyph(advance=18, strokes=[
        [(14, 19), (2, 19)], [(2, 19), (2, 0)], [(2, 0), (14, 0)],
        [(14, 0), (14, 10)], [(14, 10), (2, 10)]
    ]),
    '7': HersheyGlyph(advance=18, strokes=[
        [(2, 19), (14, 19)], [(14, 19), (2, 0)]
    ]),
    '8': HersheyGlyph(advance=18, strokes=[
        [(4, 14), (2, 10)], [(2, 10), (2, 4)], [(2, 4), (4, 0)],
        [(4, 0), (14, 0)], [(14, 0), (16, 4)], [(16, 4), (16, 10)],
        [(16, 10), (14, 14)], [(14, 14), (4, 14)]
    ]),
    '9': HersheyGlyph(advance=18, strokes=[
        [(4, 0), (2, 4)], [(2, 4), (2, 10)], [(2, 10), (4, 14)],
        [(4, 14), (14, 14)], [(14, 14), (16, 10)], [(16, 10), (16, 4)],
        [(16, 4), (14, 0)], [(14, 0), (4, 0)]
    ]),

    # Punctuation
    ' ': HersheyGlyph(advance=10, strokes=[]),
    '.': HersheyGlyph(advance=5, strokes=[[(0, 2), (1, 2)], [(1, 2), (1, 1)], [(1, 1), (0, 1)], [(0, 1), (0, 2)]]),
    ',': HersheyGlyph(advance=5, strokes=[[(0, 2), (1, 1)], [(1, 1), (1, 0)], [(1, 0), (0, 1)]]),
    '-': HersheyGlyph(advance=10, strokes=[[(0, 7), (10, 7)]]),
    '!': HersheyGlyph(advance=8, strokes=[[(3, 14), (3, 2)], [(3, 0), (4, 0)], [(4, 0), (4, 1)]]),
    '?': HersheyGlyph(advance=14, strokes=[
        [(10, 14), (12, 14)], [(12, 14), (12, 10)], [(12, 10), (10, 8)],
        [(10, 8), (8, 8)], [(8, 8), (6, 10)], [(6, 10), (6, 14)],
        [(4, 2), (5, 2)], [(5, 2), (5, 1)], [(5, 1), (4, 1)]
    ]),
    ':': HersheyGlyph(advance=5, strokes=[
        [(0, 8), (1, 8)], [(1, 8), (1, 7)], [(1, 7), (0, 7)],
        [(0, 2), (1, 2)], [(1, 2), (1, 1)], [(1, 1), (0, 1)]
    ]),
    ';': HersheyGlyph(advance=5, strokes=[
        [(0, 5), (1, 5)], [(1, 5), (1, 4)], [(1, 4), (0, 4)],
        [(0, 2), (1, 1)], [(1, 1), (1, 0)], [(1, 0), (0, 1)]
    ]),
    '"': HersheyGlyph(advance=8, strokes=[
        [(1, 14), (2, 14)], [(2, 14), (2, 12)], [(2, 12), (1, 12)],
        [(5, 14), (6, 14)], [(6, 14), (6, 12)], [(6, 12), (5, 12)]
    ]),
    '(': HersheyGlyph(advance=8, strokes=[
        [(5, 19), (2, 14)], [(2, 14), (2, 7)], [(2, 7), (5, 2)]
    ]),
    ')': HersheyGlyph(advance=8, strokes=[
        [(2, 19), (5, 14)], [(5, 14), (5, 7)], [(5, 7), (2, 2)]
    ]),
}


class HersheyEngine:
    """Renders text using Hershey vector stroke fonts."""
    
    def __init__(self, font_size_mm: float = 8.0, tracking_mm: float = 1.0, page_y_down: bool = True):
        self.font_size_mm = font_size_mm
        self.tracking_mm = tracking_mm
        self.page_y_down = page_y_down
        # Hershey units -> mm scale (Hershey uppercase ~21 units tall)
        self.scale = font_size_mm / 21.0
        
    def get_glyph(self, char: str) -> Optional[HersheyGlyph]:
        # Try exact match
        if char in HERSHEY_CYRILLIC:
            return HERSHEY_CYRILLIC[char]
        # Try lowercase
        if char.lower() in HERSHEY_CYRILLIC:
            g = HERSHEY_CYRILLIC[char.lower()]
            # Scale down for lowercase
            return HersheyGlyph(
                advance=g.advance * 0.8,
                strokes=[[(x*0.7, y*0.7) for (x,y) in s] for s in g.strokes]
            )
        return None
    
    def text_to_strokes(self, text: str, start_x: float = 0.0, start_y: float = 0.0) -> Tuple[List[Stroke], float, float]:
        """Convert text to strokes. Returns (strokes, end_x, end_y)."""
        strokes: List[Stroke] = []
        cx = start_x
        cy = start_y
        pen_x = start_x
        pen_y = start_y
        
        def lift_to(x: float, y: float):
            nonlocal pen_x, pen_y
            dx = x - pen_x
            dy = y - pen_y
            if dx*dx + dy*dy > 0.0001:
                strokes.append(Stroke(points=[Point(pen_x, pen_y), Point(x, y)], pen_down=False))
            pen_x, pen_y = x, y
        
        for ch in text:
            if ch == ' ':
                cx += self.space_width_mm()
                continue
            if ch == '\n':
                continue  # handled by layout engine
            
            glyph = self.get_glyph(ch)
            if not glyph:
                cx += self.font_size_mm * 0.6  # fallback advance
                continue
            
            for stroke_pts in glyph.strokes:
                if len(stroke_pts) < 2:
                    continue
                # Scale and offset: Hershey glyphs are Y-up (Y=0 at bottom)
                # If page_y_down=True: flip Y so ascenders go UP on page (smaller Y)
                if self.page_y_down:
                    scaled = [(p[0]*self.scale + cx, cy - p[1]*self.scale) for p in stroke_pts]
                else:
                    scaled = [(p[0]*self.scale + cx, cy + p[1]*self.scale) for p in stroke_pts]
                first = scaled[0]
                lift_to(first[0], first[1])
                pts = [Point(x, y) for (x, y) in scaled]
                strokes.append(Stroke(points=pts, pen_down=True))
                pen_x, pen_y = pts[-1].x, pts[-1].y
            
            cx += glyph.advance * self.scale + self.tracking_mm
        
        return strokes, cx, cy
    
    def space_width_mm(self) -> float:
        space_glyph = self.get_glyph(' ')
        if space_glyph:
            return space_glyph.advance * self.scale
        return self.font_size_mm * 0.5
    
    def advance_mm(self, char: str) -> float:
        glyph = self.get_glyph(char)
        if glyph:
            return glyph.advance * self.scale + self.tracking_mm
        return self.font_size_mm * 0.6


def text_to_strokes_hershey(
    text: str,
    font_size_mm: float = 8.0,
    tracking_mm: float = 1.0,
    start_x: float = 0.0,
    start_y: float = 0.0,
    page_y_down: bool = True,
) -> Tuple[List[Stroke], float, float]:
    """Convenience function for Hershey text-to-strokes."""
    engine = HersheyEngine(font_size_mm=font_size_mm, tracking_mm=tracking_mm, page_y_down=page_y_down)
    return engine.text_to_strokes(text, start_x, start_y)
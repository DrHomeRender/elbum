"""바둑판 배열 계산 — Qt 없이 도는 순수 함수.

grid_rects(n, width, height) 는 n 장을 width×height 영역에 빈틈 없이 채우는
칸 (x, y, w, h) 목록을 돌려준다. 줄마다 칸 수가 달라도 줄은 항상 가로를 꽉 채운다.
"""
from __future__ import annotations

import math


def _row_counts(n: int, rows: int) -> list[int]:
    """n 장을 rows 줄에 고르게 나눈다. 남는 장은 윗줄부터 하나씩 더."""
    base, extra = divmod(n, rows)
    return [base + (1 if r < extra else 0) for r in range(rows)]


def pick_rows(n: int, width: float, height: float, cell_aspect: float = 1.0) -> int:
    """칸의 가로세로 비가 cell_aspect 에 가장 가까워지는 줄 수."""
    best_rows, best_score = 1, float("inf")
    for rows in range(1, n + 1):
        cols = math.ceil(n / rows)
        aspect = (width / cols) / (height / rows)
        score = abs(math.log(aspect / cell_aspect))
        if score < best_score:
            best_rows, best_score = rows, score
    return best_rows


def grid_rects(n: int, width: int, height: int, cell_aspect: float = 1.0) -> list[tuple[int, int, int, int]]:
    """n 장을 width×height 에 꽉 채우는 칸 목록(픽셀, 정수). 겹침·빈틈 없음."""
    if n <= 0 or width <= 0 or height <= 0:
        return []
    rows = pick_rows(n, width, height, cell_aspect)
    rects: list[tuple[int, int, int, int]] = []
    for r, count in enumerate(_row_counts(n, rows)):
        top = round(r * height / rows)
        bottom = round((r + 1) * height / rows)
        for c in range(count):
            left = round(c * width / count)
            right = round((c + 1) * width / count)
            rects.append((left, top, right - left, bottom - top))
    return rects

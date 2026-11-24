"""
Визуальный критик — анализирует SVG-превью траектории пера и оценивает
качество отрисовки шрифта (как выглядит текст на бумаге).

Проверяет:
- Зеркальность текста (направление оси X)
- Разрывы внутри букв (конец одного штриха далеко от начала следующего)
- Наложения букв друг на друга
- Шум/зигзаги (резкие изменения направления)
- Размер букв (высота, ширина)
- Пропуски символов (меньше контуров, чем букв в тексте)

Запуск:  python3 backend/visual_critic.py <svg_путь> <текст>
"""

from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
except Exception:
    yaml = None

from pathlib import Path

# ---------------------------------------------------------------------------
# Модели
# ---------------------------------------------------------------------------


@dataclass
class VisualIssue:
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW | INFO
    check: str
    message: str
    suggestion: str
    detail: str = ""


@dataclass
class VisualReport:
    total_issues: int = 0
    issues: List[VisualIssue] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Парсинг SVG
# ---------------------------------------------------------------------------


def _parse_svg_polylines(svg_text: str) -> List[Dict[str, Any]]:
    """Извлекает все polyline из SVG и возвращает список точек с атрибутами."""
    polylines: List[Dict[str, Any]] = []

    # Находим все теги <polyline ...>
    for m in re.finditer(r'<polyline\s+([^>]*)\s*/?>', svg_text):
        attrs = m.group(1)
        points_str = re.search(r'points="([^"]*)"', attrs)
        stroke_str = re.search(r'stroke="([^"]*)"', attrs)
        stroke_width_str = re.search(r'stroke-width="([^"]*)"', attrs)
        pen_down_str = re.search(r'stroke="#([0-9a-fA-F]{3,6})"', attrs)

        if not points_str:
            continue

        pts: List[Tuple[float, float]] = []
        for pair in re.finditer(r'([\d.-]+)\s*,\s*([\d.-]+)', points_str.group(1)):
            pts.append((float(pair.group(1)), float(pair.group(2))))

        # Определяем, перо_down или up по цвету (чёрный = рисуем, серый = переезд)
        color = stroke_str.group(1) if stroke_str else "#000000"
        is_dark = int(color.lstrip("#")[:2], 16) < 128 if color.startswith("#") else True

        polylines.append({
            "points": pts,
            "pen_down": is_dark,
            "stroke_width": float(stroke_width_str.group(1)) if stroke_width_str else 0.2,
        })

    return polylines


def _group_into_characters(polylines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Группирует連続ные pen_down polyline в строки (буквы/слова)."""
    characters: List[Dict[str, Any]] = []
    current: List[Tuple[float, float]] = []
    current_pen_down = False

    for pl in polylines:
        pts = pl["points"]
        if not pts:
            continue
        if pl["pen_down"]:
            if not current_pen_down and current:
                # Закончили предыдущий штрих, начинаем новый
                characters.append({
                    "points": current,
                    "pen_down": True,
                    "bbox": _bbox(current),
                })
                current = []
            current.extend(pts)
            current_pen_down = True
        else:
            # Перо поднято — это переход, не часть буквы
            if current:
                characters.append({
                    "points": current,
                    "pen_down": True,
                    "bbox": _bbox(current),
                })
                current = []
            current_pen_down = False

    if current:
        characters.append({
            "points": current,
            "pen_down": True,
            "bbox": _bbox(current),
        })

    return characters


def _bbox(points: List[Tuple[float, float]]) -> Dict[str, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return {
        "min_x": min(xs), "max_x": max(xs),
        "min_y": min(ys), "max_y": max(ys),
        "width": max(xs) - min(xs),
        "height": max(ys) - min(ys),
    }


def _distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


# ---------------------------------------------------------------------------
# Проверки
# ---------------------------------------------------------------------------


def check_mirroring(characters: List[Dict[str, Any]]) -> List[VisualIssue]:
    """Проверяет, не зеркальный ли текст (X должен возрастать слева направо)."""
    issues: List[VisualIssue] = []
    if len(characters) < 2:
        return issues

    # Сортируем по минимальному X
    sorted_chars = sorted(characters, key=lambda c: c["bbox"]["min_x"])

    # Проверяем, что центры букв идут по возрастанию X
    centers_x = [c["bbox"]["min_x"] + c["bbox"]["width"] / 2 for c in sorted_chars]
    inversions = 0
    for i in range(1, len(centers_x)):
        if centers_x[i] < centers_x[i - 1] - 0.5:  # допуск 0.5 мм
            inversions += 1

    if inversions > len(centers_x) * 0.3:  # больше 30% инверсий — зеркало
        issues.append(VisualIssue(
            severity="CRITICAL",
            check="mirroring",
            message=f"Текст зеркальный: {inversions} из {len(centers_x)} букв идут справа налево",
            suggestion="Установите x_inverted: false в config.yaml (или true, если ваш станок инвертирован)",
            detail=f"Первые 5 центров X: {[round(c, 1) for c in centers_x[:5]]}",
        ))
    return issues


def check_letter_gaps(characters: List[Dict[str, Any]]) -> List[VisualIssue]:
    """Проверяет разрывы внутри букв (конец штриха далеко от начала следующего)."""
    issues: List[VisualIssue] = []
    for i, ch in enumerate(characters):
        pts = ch["points"]
        if len(pts) < 2:
            continue
        # Проверяем расстояние между соседними точками внутри одного штриха
        big_jumps = 0
        for j in range(1, len(pts)):
            d = _distance(pts[j - 1], pts[j])
            if d > 2.0:  # прыжок больше 2 мм — возможно разрыв
                big_jumps += 1
        if big_jumps > 0:
            issues.append(VisualIssue(
                severity="HIGH",
                check="letter_gap",
                message=f"Буква {i} имеет {big_jumps} разрыв(а) между точками (прыжок > 2 мм)",
                suggestion="Проверьте шрифт — возможно отсутствуют контуры glyph или кривая сглажена неправильно",
                detail=f"Максимальный прыжок: {max(_distance(pts[j-1], pts[j]) for j in range(1, len(pts))):.1f} мм",
            ))
    return issues


def check_letter_size(characters: List[Dict[str, Any]], expected_height_mm: float = 5.0) -> List[VisualIssue]:
    """Проверяет высоту букв против ожидаемого размера клетки."""
    issues: List[VisualIssue] = []
    if not characters:
        return issues

    heights = [c["bbox"]["height"] for c in characters if c["bbox"]["height"] > 0]
    if not heights:
        return issues

    avg_height = sum(heights) / len(heights)
    min_h = min(heights)
    max_h = max(heights)

    if abs(avg_height - expected_height_mm) > expected_height_mm * 0.5:
        issues.append(VisualIssue(
            severity="MEDIUM",
            check="letter_size",
            message=f"Средняя высота букв {avg_height:.1f} мм, ожидалось ~{expected_height_mm} мм",
            suggestion=f"Отрегулируйте font_size_mm (сейчас {expected_height_mm} мм цель)",
            detail=f"Минимум: {min_h:.1f} мм, Максимум: {max_h:.1f} мм",
        ))

    # Буквы сильно отличаются по высоте (пропуски/лишние)
    if max_h > min_h * 3 and len(heights) > 3:
        issues.append(VisualIssue(
            severity="MEDIUM",
            check="letter_size_variance",
            message=f"Буквы сильно различаются по высоте ({min_h:.1f}–{max_h:.1f} мм)",
            suggestion="Проверьте, не пропущены ли буквы или не добавлены лишние контуры",
            detail="",
        ))
    return issues


def check_noise(characters: List[Dict[str, Any]]) -> List[VisualIssue]:
    """Проверяет шум/зигзаги (резкие изменения направления)."""
    issues: List[VisualIssue] = []
    for i, ch in enumerate(characters):
        pts = ch["points"]
        if len(pts) < 3:
            continue
        sharp_turns = 0
        for j in range(1, len(pts) - 1):
            v1 = (pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1])
            v2 = (pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1])
            len1 = math.hypot(*v1)
            len2 = math.hypot(*v2)
            if len1 == 0 or len2 == 0:
                continue
            dot = v1[0] * v2[0] + v1[1] * v2[1]
            cos_angle = dot / (len1 * len2)
            cos_angle = max(-1.0, min(1.0, cos_angle))
            angle = math.degrees(math.acos(cos_angle))
            if angle > 140:  # резкий поворот более 140 градусов
                sharp_turns += 1
        if sharp_turns > len(pts) * 0.3:
            issues.append(VisualIssue(
                severity="MEDIUM",
                check="noise",
                message=f"Буква {i} имеет много резких поворотов ({sharp_turns} из {len(pts)}) — текст выглядит неровно",
                suggestion="Уменьшите handwriting_jitter_mm в config.yaml (по умолчанию 0.0)",
                detail=f"Количество точек: {len(pts)}",
            ))
    return issues


def check_overlap(characters: List[Dict[str, Any]]) -> List[VisualIssue]:
    """Проверяет наложение букв друг на друга."""
    issues: List[VisualIssue] = []
    for i in range(len(characters)):
        for j in range(i + 1, len(characters)):
            b1 = characters[i]["bbox"]
            b2 = characters[j]["bbox"]
            # Проверяем пересечение bounding box'ов
            overlap_x = min(b1["max_x"], b2["max_x"]) - max(b1["min_x"], b2["min_x"])
            overlap_y = min(b1["max_y"], b2["max_y"]) - max(b1["min_y"], b2["min_y"])
            if overlap_x > 0 and overlap_y > 0:
                overlap_area = overlap_x * overlap_y
                min_area = min(b1["width"] * b1["height"], b2["width"] * b2["height"])
                if min_area > 0 and overlap_area / min_area > 0.5:
                    issues.append(VisualIssue(
                        severity="HIGH",
                        check="overlap",
                        message=f"Буквы {i} и {j} накладываются друг на друга (перекрытие > 50%)",
                        suggestion="Увеличьте tracking_mm (интервал между буквами) в настройках",
                        detail=f"Перекрытие: {overlap_area:.1f} мм²",
                    ))
    return issues


def check_character_count(text: str, characters: List[Dict[str, Any]]) -> List[VisualIssue]:
    """Проверяет, не пропущены ли буквы."""
    issues: List[VisualIssue] = []
    # Считаем только видимые символы (без пробелов)
    visible_chars = [c for c in text if not c.isspace()]
    expected = len(visible_chars)
    found = len(characters)

    if expected > 0 and found < expected * 0.8:
        missing = expected - found
        issues.append(VisualIssue(
            severity="HIGH",
            check="missing_chars",
            message=f"Ожидалось {expected} букв, нарисовано {found} (пропущено ~{missing})",
            suggestion="Проверьте поддержку кириллицы в шрифте — отсутствующие буквы не рисуются",
            detail=f"Текст: '{text[:50]}...'",
        ))
    return issues


# ---------------------------------------------------------------------------
# Главная функция
# ---------------------------------------------------------------------------


def analyze_svg(svg_text: str, text: str = "", expected_height_mm: float = 5.0) -> VisualReport:
    """Полный визуальный анализ SVG-превью."""
    report = VisualReport()

    polylines = _parse_svg_polylines(svg_text)
    characters = _group_into_characters(polylines)

    # Метрики
    report.metrics = {
        "total_polylines": len(polylines),
        "pen_down_polylines": sum(1 for p in polylines if p["pen_down"]),
        "characters_found": len(characters),
        "expected_chars": len([c for c in text if not c.isspace()]),
        "svg_length_chars": len(svg_text),
    }

    # Все проверки
    all_issues: List[VisualIssue] = []
    all_issues.extend(check_mirroring(characters))
    all_issues.extend(check_letter_gaps(characters))
    all_issues.extend(check_letter_size(characters, expected_height_mm))
    all_issues.extend(check_noise(characters))
    all_issues.extend(check_overlap(characters))
    all_issues.extend(check_character_count(text, characters))

    report.issues = all_issues
    report.total_issues = len(all_issues)
    return report


def analyze_layout_result(layout_result: Any) -> VisualReport:
    """Анализирует LayoutResult (с preview_svg и pages)."""
    svg_text = getattr(layout_result, "preview_svg", "") or ""
    # Извлекаем текст из layout_result, если есть
    text = ""
    if hasattr(layout_result, "preset"):
        pass  # текст не хранится в LayoutResult, передаём пустую строку
    return analyze_svg(svg_text, text=text)


def run_cli(svg_path: str, text: str = "", expected_height_mm: float = 5.0) -> None:
    """CLI точка входа."""
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg_text = fh.read()

    report = analyze_svg(svg_text, text=text, expected_height_mm=expected_height_mm)

    print("=" * 70)
    print("  ВИЗУАЛЬНЫЙ КРИТИК — АНАЛИЗ SVG-ПРЕВЬЮ")
    print("=" * 70)
    print(f"Всего проблем: {report.total_issues}")
    print()
    print("Метрики:")
    for k, v in report.metrics.items():
        print(f"  {k}: {v}")
    print()

    if not report.issues:
        print("✓ Проблем не найден — текст выглядит корректно")
    else:
        for issue in report.issues:
            print(f"[{issue.severity}] {issue.check}: {issue.message}")
            print(f"         → {issue.suggestion}")
            if issue.detail:
                print(f"         подробности: {issue.detail}")
            print()

    if report.total_issues > 0:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python3 visual_critic.py <svg_файл> [текст] [высота_буквы_мм]")
        sys.exit(1)
    svg_path = sys.argv[1]
    text = sys.argv[2] if len(sys.argv) > 2 else ""
    height = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
    run_cli(svg_path, text=text, expected_height_mm=height)

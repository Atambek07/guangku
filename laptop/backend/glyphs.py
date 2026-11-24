"""Перевод глифов TTF/OTF в векторные полилинии (траектории пера).

Режимы рендеринга:
  - contour  — контурный (outline): рисует внешний контур буквы (текущий дефолт)
  - centerline — центр линий (single stroke): извлекает медианную ось/скелет глифа
                 для имитации одиночного штриха пера
  - hershey  — векторные штриховые шрифты Hershey (встроены, не требуют TTF)

Алгоритм centerline:
  1. Получаем контуры глифа через RecordingPen
  2. Для каждого контура строим упрощенную медианную ось:
     - Сэмплируем контур равномерно
     - Находим пары противоположных точек (по нормалям)
     - Строим центральную линию между ними
  3. Объединяем центральные линии всех контуров в один штрих

Для надёжной кириллицы рекомендуется centerline или hershey.
"""

from __future__ import annotations

import math
import os
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

from backend.config import CONFIG
from backend.hershey import HersheyEngine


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
class GlyphPath:
    char: str
    codepoint: int
    strokes: List[Stroke] = field(default_factory=list)
    advance: float = 0.0  # ширина глифа в font units (до scaling)
    drawn: bool = False


def _sample_cubic(p0, p1, p2, p3, n: int = 12) -> List[Tuple[float, float]]:
    """Равномерная семпляция кубической кривой Безье p0->p3 с контролями p1, p2."""
    pts: List[Tuple[float, float]] = []
    for i in range(n + 1):
        t = i / n
        it = 1.0 - t
        x = (it ** 3) * p0[0] + 3 * (it ** 2) * t * p1[0] + 3 * it * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        y = (it ** 3) * p0[1] + 3 * (it ** 2) * t * p1[1] + 3 * it * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        pts.append((x, y))
    return pts


def _sample_quadratic(p0, p1, p2, n: int = 12) -> List[Tuple[float, float]]:
    """Равномерная семпляция квадратичной кривой p0->p2 с контролем p1."""
    pts: List[Tuple[float, float]] = []
    for i in range(n + 1):
        t = i / n
        it = 1.0 - t
        x = (it ** 2) * p0[0] + 2 * it * t * p1[0] + (t ** 2) * p2[0]
        y = (it ** 2) * p0[1] + 2 * it * t * p1[1] + (t ** 2) * p2[1]
        pts.append((x, y))
    return pts


def _points_from_pen(pen: RecordingPen) -> List[List[Point]]:
    """Преобразует записи RecordingPen в список контуров (списков точек в font units)."""
    contours: List[List[Point]] = []
    current: List[Point] = []
    open_path = False
    SAMPLES = 12

    def ensure_start(pt):
        nonlocal current, open_path
        if not open_path:
            current = [Point(pt[0], pt[1])]
            open_path = True
        else:
            current.append(Point(pt[0], pt[1]))

    for entry in pen.value:
        kind = entry[0]
        args = entry[1]  # RecordingPen хранит аргументы вызова в entry[1] (кортеж)

        if kind == "moveTo":
            if open_path and current:
                contours.append(current)
            pt = args[0]
            current = [Point(pt[0], pt[1])]
            open_path = True

        elif kind == "lineTo":
            if not open_path:
                current = [Point(args[0][0], args[0][1])]
                open_path = True
            else:
                current.append(Point(args[0][0], args[0][1]))

        elif kind == "curveTo":
            # fontTools Pen: curveTo(c1, c2, end) — кубическая Безье.
            pts = list(args)
            if len(pts) == 1:
                ensure_start(pts[0])
            elif len(pts) == 3:
                if not open_path:
                    current = [Point(pts[0][0], pts[0][1])]
                    open_path = True
                p0 = (current[-1].x, current[-1].y)
                for (x, y) in _sample_cubic(p0, pts[0], pts[1], pts[2], SAMPLES)[1:]:
                    current.append(Point(x, y))
                open_path = True
            else:
                # защита от необычного количества точек: соединяем отрезками
                if not open_path:
                    current = [Point(pts[0][0], pts[0][1])]
                    open_path = True
                for pt in pts[1:]:
                    current.append(Point(pt[0], pt[1]))

        elif kind == "qCurveTo":
            # TrueType квадратичная: все точки кроме последней — управление (off-curve),
            # последняя — точка на контуре. Между соседними управлениями подразумевается
            # implied on-curve точка (середина).
            pts = list(args)
            if not pts:
                continue
            if len(pts) == 1:
                ensure_start(pts[0])
                continue
            if not open_path:
                current = [Point(pts[0][0], pts[0][1])]
                open_path = True
            p0 = (current[-1].x, current[-1].y)
            off = [(pt[0], pt[1]) for pt in pts[:-1]]
            end = (pts[-1][0], pts[-1][1])
            buf = [p0] + off
            n_buf = len(buf)
            for i in range(n_buf - 1):
                c1 = buf[i]
                c2 = buf[i + 1]
                if i + 2 < n_buf:
                    end_pt = ((c2[0] + buf[i + 2][0]) / 2.0, (c2[1] + buf[i + 2][1]) / 2.0)
                else:
                    end_pt = end
                for (x, y) in _sample_quadratic(c1, c2, end_pt, SAMPLES)[1:]:
                    current.append(Point(x, y))
            open_path = True

        elif kind == "closePath":
            if current and len(current) > 1:
                current.append(Point(current[0].x, current[0].y))  # замкнуть контур
            if current:
                contours.append(current)
            current = []
            open_path = False

    if open_path and current:
        contours.append(current)
    return contours


def _contour_to_polyline(contour: List[Point], samples_per_segment: int = 8) -> List[Tuple[float, float]]:
    """Контур в набор точек с равномерной семпляцией сегментов."""
    if len(contour) < 2:
        return [(contour[0].x, contour[0].y)] if contour else []
    pts = []
    for i in range(len(contour)):
        p1 = contour[i]
        p2 = contour[(i + 1) % len(contour)]
        for s in range(samples_per_segment):
            t = s / samples_per_segment
            x = p1.x * (1 - t) + p2.x * t
            y = p1.y * (1 - t) + p2.y * t
            pts.append((x, y))
    return pts


def _polygon_area(pts: List[Tuple[float, float]]) -> float:
    """Площадь полигона (для определения направления обхода)."""
    area = 0.0
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        area += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
    return area / 2.0


def _resample_polyline(pts: List[Tuple[float, float]], step: float) -> List[Tuple[float, float]]:
    """Пересэмплирование полилинии с фиксированным шагом."""
    if len(pts) < 2:
        return pts
    # Вычисляем длину каждого сегмента
    seg_lens = []
    total = 0.0
    for i in range(1, len(pts)):
        dx = pts[i][0] - pts[i-1][0]
        dy = pts[i][1] - pts[i-1][1]
        l = math.hypot(dx, dy)
        seg_lens.append(l)
        total += l
    if total == 0:
        return [pts[0]]
    # Создаем новые точки с равным шагом
    num_samples = max(2, int(total / step))
    out = []
    for i in range(num_samples + 1):
        target_dist = total * i / num_samples
        # Находим сегмент
        accum = 0.0
        for j, l in enumerate(seg_lens):
            if accum + l >= target_dist or j == len(seg_lens) - 1:
                t = (target_dist - accum) / l if l > 0 else 0
                t = max(0, min(1, t))
                x = pts[j][0] * (1 - t) + pts[j+1][0] * t
                y = pts[j][1] * (1 - t) + pts[j+1][1] * t
                out.append((x, y))
                break
            accum += l
    return out


def _compute_centerline(contour: List[Point], step: float = 10.0) -> List[Tuple[float, float]]:
    """
    Вычисляет приближенную медианную ось (centerline) замкнутого контура.
    Использует метод: сэмплируем контур, для каждой точки находим ближайшую
    противоположную точку (по нормали), строим среднюю линию.
    """
    if len(contour) < 4:
        return []
    
    # Переводим в полилинию с равномерным шагом
    poly = _contour_to_polyline(contour, samples_per_segment=16)
    if len(poly) < 10:
        return []
    
    # Ресемплируем с фиксированным шагом
    poly = _resample_polyline(poly, step)
    if len(poly) < 10:
        return []
    
    n = len(poly)
    # Для каждой точки ищем "противоположную" по индексу (приближенно диаметрально)
    half = n // 2
    centerline = []
    
    for i in range(n):
        p1 = poly[i]
        p2 = poly[(i + half) % n]
        # Средняя точка между парой
        cx = (p1[0] + p2[0]) / 2.0
        cy = (p1[1] + p2[1]) / 2.0
        centerline.append((cx, cy))
    
    # Сглаживаем и убираем дубликаты
    smoothed = []
    for pt in centerline:
        if not smoothed or math.hypot(pt[0] - smoothed[-1][0], pt[1] - smoothed[-1][1]) > step * 0.3:
            smoothed.append(pt)
    
    return smoothed


def _merge_strokes(strokes: List[List[Tuple[float, float]]], max_gap: float = 50.0) -> List[Tuple[float, float]]:
    """Объединяет несколько штрихов в один, если они близко."""
    if not strokes:
        return []
    if len(strokes) == 1:
        return strokes[0]
    
    # Простая эвристика: начинаем с первого, ищем ближайший конец к следующему началу
    merged = list(strokes[0])
    remaining = strokes[1:]
    
    while remaining:
        best_idx = -1
        best_dist = float('inf')
        best_reverse = False
        last_pt = merged[-1]
        
        for i, stroke in enumerate(remaining):
            # Пробуем присоединить в прямом порядке
            first_pt = stroke[0]
            d = math.hypot(first_pt[0] - last_pt[0], first_pt[1] - last_pt[1])
            if d < best_dist:
                best_dist = d
                best_idx = i
                best_reverse = False
            # Пробуем в обратном
            last_stroke_pt = stroke[-1]
            d = math.hypot(last_stroke_pt[0] - last_pt[0], last_stroke_pt[1] - last_pt[1])
            if d < best_dist:
                best_dist = d
                best_idx = i
                best_reverse = True
        
        if best_dist > max_gap or best_idx == -1:
            # Слишком далеко — разрываем (поднимаем перо)
            # Просто добавляем как есть
            merged.extend(remaining[0])
            remaining.pop(0)
        else:
            stroke = remaining.pop(best_idx)
            if best_reverse:
                stroke = list(reversed(stroke))
            # Добавляем переезд (pen_up) если есть зазор
            if best_dist > 0.1:
                merged.append(stroke[0])  # переход
            merged.extend(stroke)
    
    return merged


class GlyphEngine:
    def __init__(self, font_path: str,
                 font_size_mm: float = CONFIG.default_font_size_mm,
                 tracking_mm: float = CONFIG.default_tracking_mm,
                 slant_deg: float = CONFIG.default_slant_deg,
                 baseline_shift_mm: float = 0.0,
                 scale_x: float = 1.0,
                 scale_y: float = 1.0,
                 handwriting_jitter_mm: float = CONFIG.default_handwriting_jitter_mm,
                 baseline_jitter_mm: float = CONFIG.default_baseline_jitter_mm,
                 render_mode: str = "contour",  # contour | centerline | hershey
                 page_y_down: bool = True):  # True: page Y grows downward (top-left origin)
        self.font_path = font_path
        self.font_size_mm = font_size_mm
        self.tracking_mm = tracking_mm
        self.slant_rad = math.radians(slant_deg)
        self.baseline_shift_mm = baseline_shift_mm
        self.scale_x = scale_x
        self.scale_y = scale_y
        self.handwriting_jitter_mm = handwriting_jitter_mm
        self.baseline_jitter_mm = baseline_jitter_mm
        self.render_mode = render_mode
        self.page_y_down = page_y_down  # If True, flip glyph Y (font Y-up → page Y-down)
        
        # Для Hershey режима не загружаем TTF
        if render_mode == "hershey":
            self.hershey = HersheyEngine(font_size_mm=font_size_mm, tracking_mm=tracking_mm, page_y_down=page_y_down)
            self.font = None
            self.glyf = None
            self.cmap = None
            self.units_per_em = 1000
            self.scale = font_size_mm / 21.0  # Hershey units -> mm
            self.hmtx = None
        else:
            self.hershey = None
            self.font = TTFont(font_path)
            self.glyf = self.font["glyf"]
            self.cmap = self.font.getBestCmap()
            self.units_per_em = int(self.font["head"].unitsPerEm)
            self.scale = font_size_mm / self.units_per_em  # font units -> мм
            self.hmtx = self.font["hmtx"]
        
        self._cache: Dict[int, GlyphPath] = {}

        # Информация о шрифте для интерфейса
        if render_mode != "hershey":
            name_table = self.font["name"]
            self.family_name = self._get_name(name_table, 1) or os.path.splitext(os.path.basename(font_path))[0]
            self.full_name = self._get_name(name_table, 4) or self.family_name
        else:
            self.family_name = "Hershey Cyrillic"
            self.full_name = "Hershey Cyrillic"

    def _get_name(self, name_table, name_id: int) -> str | None:
        try:
            for record in name_table.names:
                if record.nameID == name_id:
                    return record.toUnicode()
        except Exception:
            pass
        return None

    def get_glyph_path(self, char: str) -> GlyphPath:
        cp = ord(char)
        cache_key = (cp, self.render_mode)
        if cache_key in self._cache:
            return self._cache[cache_key]

        path = GlyphPath(char=char, codepoint=cp)

        # Hershey режим - используем векторные штриховые шрифты
        if self.render_mode == "hershey":
            if self.hershey is None:
                self.hershey = HersheyEngine(font_size_mm=self.font_size_mm, tracking_mm=self.tracking_mm, page_y_down=self.page_y_down)
            
            glyph = self.hershey.get_glyph(char)
            if glyph is None:
                path.advance = self.font_size_mm * 0.6
                self._cache[cache_key] = path
                return path
            
            strokes: List[Stroke] = []
            for stroke_pts in glyph.strokes:
                if len(stroke_pts) < 2:
                    continue
                # Масштабируем Hershey units -> мм и применяем инверсию Y для page_y_down
                # Hershey glyphs: Y-up (Y=0 at bottom)
                # page_y_down=True: flip Y so ascenders go UP on page (smaller Y)
                if self.page_y_down:
                    pts = [Point(x * self.scale, -y * self.scale) for (x, y) in stroke_pts]
                else:
                    pts = [Point(x * self.scale, y * self.scale) for (x, y) in stroke_pts]
                strokes.append(Stroke(points=pts, pen_down=True))
            
            path.strokes = strokes
            path.advance = glyph.advance * self.scale  # advance уже в Hershey units
            path.drawn = len(path.strokes) > 0
            self._cache[cache_key] = path
            return path

        # TTF режимы (contour, centerline)
        glyph_name = self.cmap.get(cp)
        if glyph_name is None:
            path.advance = self._advance_for_char(char)
            self._cache[cache_key] = path
            return path

        try:
            glyph = self.glyf[glyph_name]
        except Exception:
            path.advance = self._advance_for_glyph_name(glyph_name)
            self._cache[cache_key] = path
            return path

        pen = RecordingPen()
        glyph.draw(pen, self.glyf)
        contours = _points_from_pen(pen)

        strokes: List[Stroke] = []
        
        if self.render_mode == "centerline":
            # Режим centerline: извлекаем медианную ось каждого контура
            centerlines = []
            for contour in contours:
                cleaned = self._clean_contour(contour)
                if len(cleaned) < 4:
                    continue
                cl = _compute_centerline(cleaned, step=max(5.0, self.units_per_em / 200))
                if len(cl) >= 2:
                    centerlines.append(cl)
            
            # Объединяем все centerline в один штрих
            if centerlines:
                merged = _merge_strokes(centerlines, max_gap=self.units_per_em / 20)
                if len(merged) >= 2:
                    pts = [Point(x, y) for (x, y) in merged]
                    strokes.append(Stroke(points=pts, pen_down=True))
        
        else:
            # Режим contour (дефолт): берем самый большой внешний контур
            best_contour = None
            best_area = 0.0
            for contour in contours:
                cleaned = self._clean_contour(contour)
                if len(cleaned) < 2:
                    continue
                area = self._contour_area(cleaned)
                if area > best_area:
                    best_area = area
                    best_contour = cleaned

            if best_contour is not None:
                strokes.append(Stroke(points=best_contour, pen_down=True))

        path.strokes = strokes
        path.advance = self._advance_for_glyph_name(glyph_name)
        path.drawn = len(path.strokes) > 0
        self._cache[cache_key] = path
        return path

    def _contour_area(self, points: List[Point]) -> float:
        area = 0.0
        for i in range(len(points)):
            j = (i + 1) % len(points)
            area += points[i].x * points[j].y - points[j].x * points[i].y
        return abs(area) / 2.0

    def _advance_for_char(self, char: str) -> float:
        # Hershey mode doesn't use cmap/hmtx
        if self.render_mode == "hershey":
            if self.hershey:
                glyph = self.hershey.get_glyph(char)
                if glyph:
                    return glyph.advance
            return self.units_per_em * 0.5  # fallback
        cp = ord(char)
        name = self.cmap.get(cp)
        if name is None:
            return 0.5 * self.units_per_em
        return self._advance_for_glyph_name(name)

    def _advance_for_glyph_name(self, name: str) -> float:
        try:
            return self.hmtx[name][0]
        except Exception:
            return 0.6 * self.units_per_em

    @staticmethod
    def _clean_contour(contour: List[Point]) -> List[Point]:
        cleaned: List[Point] = []
        for p in contour:
            if cleaned and math.hypot(p.x - cleaned[-1].x, p.y - cleaned[-1].y) < 0.001:
                continue
            cleaned.append(p)
        if len(cleaned) > 1 and math.hypot(cleaned[0].x - cleaned[-1].x,
                                            cleaned[0].y - cleaned[-1].y) < 0.001:
            cleaned.pop()
        return cleaned

    def transform_points(self, points: List[Point], offset_x: float = 0.0,
                         offset_y: float = 0.0) -> List[Tuple[float, float]]:
        """Масштабирование font units -> мм, наклон, базовая линия, смещение (мм).
        Добавляет случайный шум к координатам для эффекта рукописного текста.
        
        Если page_y_down=True (страница Y вниз от левого верхнего угла):
        - Шрифт дает Y-up (TTF стандарт: Y растет вверх от базовой линии)
        - Страница Y-down: Y растет вниз от верхнего левого угла
        - Нужно инвертировать Y глифа: y = offset_y - (p.y * scale)
        - Тогда возвышенности (p.y > 0) идут ВВЕРХ (меньше Y на странице),
          а нижние выносные (p.y < 0) идут ВНИЗ (больше Y на странице)"""
        out: List[Tuple[float, float]] = []
        tan_slant = math.tan(self.slant_rad)
        baseline_offset = self.baseline_shift_mm
        jitter = self.handwriting_jitter_mm
        for p in points:
            x = p.x * self.scale * self.scale_x + offset_x
            # Y: шрифт дает Y-up, страница может быть Y-down
            glyph_y = p.y * self.scale * self.scale_y + baseline_offset
            if self.page_y_down:
                # Инвертируем Y для страницы с Y-down
                y = offset_y - glyph_y
            else:
                # Страница Y-up (стандартная декартова)
                y = offset_y + glyph_y
            if abs(tan_slant) > 1e-9:
                x = x + y * tan_slant
            # Случайный шум для эффекта рукописного текста
            if jitter > 0:
                x += random.uniform(-jitter, jitter)
                y += random.uniform(-jitter, jitter)
            out.append((round(x, 4), round(y, 4)))
        return out

    def advance_mm(self, char: str) -> float:
        return self.get_glyph_path(char).advance * self.scale * self.scale_x + self.tracking_mm

    def space_width_mm(self) -> float:
        return self._advance_for_char(" ") * self.scale * self.scale_x + self.tracking_mm


def text_to_strokes(
    text: str,
    font_path: str,
    font_size_mm: float = CONFIG.default_font_size_mm,
    tracking_mm: float = CONFIG.default_tracking_mm,
    slant_deg: float = CONFIG.default_slant_deg,
    baseline_shift_mm: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    handwriting_jitter_mm: float = CONFIG.default_handwriting_jitter_mm,
    baseline_jitter_mm: float = CONFIG.default_baseline_jitter_mm,
    start_x: float = 0.0,
    start_y: float = 0.0,
    render_mode: str = "contour",  # contour | centerline | hershey
    page_y_down: bool = True,  # страница: Y вниз от верхнего левого угла
) -> Tuple[List[Stroke], float, float]:
    """Перевести строку (без внутренних переносов) в список штрихов.

    Возвращает (strokes, end_x, end_y) в мм относительно (start_x, start_y).
    Между буквами перо поднимается (переезды pen_down=False).
    
    render_mode:
      - "contour": контурный (outline) — внешний контур буквы
      - "centerline": центр линий (single stroke) — одна линия через центр глифа
      - "hershey": встроенные векторные штриховые шрифты Hershey
    
    page_y_down: True = страница Y вниз от левого верхнего угла (стандарт для разметки)
                 False = страница Y вверх (декартова СК)
    """
    engine = GlyphEngine(font_path, font_size_mm=font_size_mm,
                         tracking_mm=tracking_mm, slant_deg=slant_deg,
                         baseline_shift_mm=baseline_shift_mm,
                         scale_x=scale_x, scale_y=scale_y,
                         handwriting_jitter_mm=handwriting_jitter_mm,
                         baseline_jitter_mm=baseline_jitter_mm,
                         render_mode=render_mode,
                         page_y_down=page_y_down)
    strokes: List[Stroke] = []
    cx = start_x
    cy = start_y

    # Текущее положение пера (перед строкой перо считается поднятым в начале)
    pen_x = start_x
    pen_y = start_y

    def lift_to(x: float, y: float) -> None:
        """Добавить штрих «перо вверх» из текущей позиции в (x, y), если нужно."""
        nonlocal pen_x, pen_y
        dx = x - pen_x
        dy = y - pen_y
        if dx * dx + dy * dy > 0.0001:
            strokes.append(Stroke(points=[Point(pen_x, pen_y), Point(x, y)], pen_down=False))
        pen_x = x
        pen_y = y

    for ch in text:
        if ch == "\n":
            continue  # перенос строки обращается вызывающим кодом
        if ch == " ":
            cx += engine.space_width_mm()
            continue
        path = engine.get_glyph_path(ch)
        if not path.drawn:
            cx += engine.advance_mm(ch)
            continue
        # Случайное смещение базовой линии для каждой буквы (как у живого человека)
        char_baseline_jitter = random.uniform(-baseline_jitter_mm, baseline_jitter_mm) if baseline_jitter_mm > 0 else 0.0
        for stroke in path.strokes:
            raw_pts = engine.transform_points(stroke.points, offset_x=cx, offset_y=cy + char_baseline_jitter)
            if len(raw_pts) < 2:
                continue
            pts = [Point(x, y) for (x, y) in raw_pts]
            first = pts[0]
            # Поднять перо и переехать к началу этого контура
            lift_to(first.x, first.y)
            # Опустить перо и нарисовать контур
            strokes.append(Stroke(points=pts, pen_down=True))
            pen_x, pen_y = pts[-1].x, pts[-1].y
        cx += engine.advance_mm(ch)
    return strokes, cx, cy
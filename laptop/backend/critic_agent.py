"""
Критический агент проекта «Графдзеркало».

Анализирует код, конфигурацию, интерфейс и документацию на наличие:
- Логических ошибок в работе плоттера (З-ось, инверсия, буфер GRBL)
- Проблем с кириллицей и шрифтами
- Уязвимостей и проблем безопасности
- Проблем с интерфейсом и UX
- Отсутствующей документации
- Крайних случаев (edge cases)

Запуск:  python3 backend/critic_agent.py
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

try:
    import yaml
except Exception:
    yaml = None

ROOT = Path(__file__).resolve().parent.parent  # laptop/
BACKEND = ROOT / "backend"
STATIC = ROOT / "static"
CONFIG_YAML = ROOT / "config.yaml"
README = ROOT / "README.md"
GUIDE = ROOT / "GUIDE_RU.md"

try:
    from backend.visual_critic import analyze_svg
    VISUAL_CRITIC_AVAILABLE = True
except Exception:
    VISUAL_CRITIC_AVAILABLE = False


@dataclass
class Issue:
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW | INFO
    category: str
    file: str
    line: int
    message: str
    suggestion: str


class CriticAgent:
    def __init__(self):
        self.issues: List[Issue] = []

    def add(self, severity: str, category: str, file: str, line: int,
            message: str, suggestion: str) -> None:
        self.issues.append(Issue(severity, category, file, line, message, suggestion))

    # ------------------------------------------------------------------ #
    #  Проверки
    # ------------------------------------------------------------------ #

    def check_python_syntax(self) -> None:
        """Все .py файлы должны компилироваться без ошибок."""
        for py in BACKEND.rglob("*.py"):
            try:
                with open(py, "r", encoding="utf-8") as fh:
                    source = fh.read()
                ast.parse(source, filename=str(py))
            except SyntaxError as exc:
                self.add(
                    "CRITICAL", "syntax", str(py.relative_to(ROOT)),
                    exc.lineno or 0,
                    f"Синтаксическая ошибка: {exc.msg}",
                    "Исправить синтаксис Python",
                )

    def _get_nested(self, data: dict, dotted_key: str) -> Any:
        """Получить значение по точечному ключу, например 'serial.port'."""
        cur = data
        for part in dotted_key.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur

    def check_config_defaults(self) -> None:
        """Конфиг должен содержать все критические параметры с разумными значениями по умолчанию."""
        if not CONFIG_YAML.exists():
            self.add("CRITICAL", "config", "config.yaml", 0,
                     "config.yaml не найден", "Создать config.yaml из примера")
            return
        with open(CONFIG_YAML, "r", encoding="utf-8") as fh:
            content = yaml.safe_load(fh) or {}

        required_keys = {
            "serial.port": ("Порт USB-Serial", "указать /dev/ttyUSB0 или /dev/ttyACM0"),
            "serial.baudrate": ("Скорость порта", "115200 для GRBL v1.1"),
            "machine.steps_per_mm_x": ("Шагов на мм по X", "зависит от механики"),
            "machine.steps_per_mm_y": ("Шагов на мм по Y", "зависит от механики"),
            "machine.work_width_mm": ("Ширина рабочей зоны", "210 мм для A4"),
            "machine.work_height_mm": ("Высота рабочей зоны", "300 мм по ТЗ"),
            "pen.z_down_mm": ("Высота перо вниз", "должно касаться бумаги"),
            "pen.z_up_mm": ("Высота перо вверх", "должно быть выше бумаги"),
            "feed.write": ("Скорость записи", "мм/мин"),
            "feed.travel": ("Скорость переезда", "мм/мин"),
        }
        for key, (desc, hint) in required_keys.items():
            if self._get_nested(content, key) is None:
                self.add("HIGH", "config", "config.yaml", 0,
                         f"Отсутствует параметр {key} ({desc})",
                         f"Добавить {key} в config.yaml — {hint}")

    def check_cyrillic_coverage(self) -> None:
        """Шрифты в fonts/ должны иметь достаточную кириллицу."""
        fonts_dir = ROOT / "fonts"
        if not fonts_dir.exists():
            self.add("MEDIUM", "fonts", "fonts/", 0,
                     "Папка fonts/ не найдена", "Создать папку fonts/ и положить .ttf/.otf")
            return
        ttf_files = list(fonts_dir.glob("*.ttf")) + list(fonts_dir.glob("*.otf"))
        if not ttf_files:
            self.add("HIGH", "fonts", "fonts/", 0,
                     "Нет шрифтов .ttf/.otf в папке fonts/",
                     "Положить рукописный шрифт с поддержкой кириллицы")

    def check_grbl_buffer_logic(self) -> None:
        """Стример GRBL должен контролировать количество未подтверждённых команд."""
        serial_link = BACKEND / "serial_link.py"
        if not serial_link.exists():
            return
        with open(serial_link, "r", encoding="utf-8") as fh:
            src = fh.read()
        if "max_inflight" not in src:
            self.add("HIGH", "grbl", "backend/serial_link.py", 0,
                     "Нет контроля кольцевого буфера GRBL (max_inflight)",
                     "Добавить лимит неподтверждённых команд, иначе буфер переполнится")
        if "inflight" not in src:
            self.add("HIGH", "grbl", "backend/serial_link.py", 0,
                     "Нет учёта в полёте команд (inflight counter)",
                     "Добавить счётчик команд, ожидающих 'ok'")

    def check_pen_safety(self) -> None:
        """Команды подъёма/опускания перо должны быть безопасными."""
        config = BACKEND / "config.py"
        if not config.exists():
            return
        with open(config, "r", encoding="utf-8") as fh:
            src = fh.read()
        if "z_down_mm" not in src or "z_up_mm" not in src:
            self.add("HIGH", "pen", "backend/config.py", 0,
                     "Нет параметров высоты перо z_down_mm / z_up_mm",
                     "Добавить z_down_mm и z_up_mm в секцию pen config.yaml")

    def check_web_interface(self) -> None:
        """Веб-интерфейс должен содержать основные элементы управления."""
        index = STATIC / "index.html"
        if not index.exists():
            self.add("HIGH", "ui", "static/index.html", 0,
                     "Отсутствует static/index.html", "Создать веб-интерфейс")
            return
        with open(index, "r", encoding="utf-8") as fh:
            html = fh.read()
        required_ui = {
            "btn-connect": "Кнопка подключения",
            "btn-disconnect": "Кнопка отключения",
            "btn-pause": "Кнопка паузы",
            "btn-stop": "Кнопка стопа",
            "btn-home": "Кнопка domu (homing)",
            "btn-zero": "Кнопка нуля (G92)",
            "btn-pen-down": "Кнопка перо вниз",
            "btn-pen-up": "Кнопка перо вверх",
            "sel-port": "Выбор порта",
            "txt-content": "Поле ввода текста",
        }
        for elem_id, desc in required_ui.items():
            if f'id="{elem_id}"' not in html:
                self.add("MEDIUM", "ui", "static/index.html", 0,
                         f"Отсутствует элемент интерфейса: {desc} ({elem_id})",
                         f"Добавить кнопку/поле {elem_id} в интерфейс")

    def check_api_endpoints(self) -> None:
        """Все критические API endpoints должны存在."""
        main = BACKEND / "main.py"
        if not main.exists():
            return
        with open(main, "r", encoding="utf-8") as fh:
            src = fh.read()
        required_endpoints = [
            "/api/fonts", "/api/presets", "/api/layout", "/api/gcode",
            "/api/serial/connect", "/api/serial/disconnect",
            "/api/serial/status", "/api/serial/stream",
            "/api/serial/pause", "/api/serial/resume", "/api/serial/stop",
            "/api/serial/home", "/api/serial/zero",
        ]
        for ep in required_endpoints:
            if ep not in src:
                self.add("HIGH", "api", "backend/main.py", 0,
                         f"Отсутствует API endpoint {ep}",
                         f"Добавить маршрут {ep} в main.py")

    def check_edge_cases(self) -> None:
        """Проверка обработки крайних случаев."""
        main = BACKEND / "main.py"
        if not main.exists():
            return
        with open(main, "r", encoding="utf-8") as fh:
            src = fh.read()

        # Пустой текст
        if 'text.strip()' not in src and 'not text' not in src:
            self.add("MEDIUM", "edge_case", "backend/main.py", 0,
                     "Не явно видна проверка на пустой текст в /api/layout",
                     "Добавить валидацию пустого текста перед разметкой")

        # Отсутствие шрифта
        if "default_font" not in src and "find_font" not in src:
            self.add("MEDIUM", "edge_case", "backend/main.py", 0,
                     "Нет fallback на шрифт по умолчанию",
                     "Добавить выбор шрифта по умолчанию, если пользователь не указал")

        # Порт не выбран — ищем simulate во всех python-файлах бэкенда
        simulate_found = False
        for py in BACKEND.rglob("*.py"):
            with open(py, "r", encoding="utf-8") as fh:
                py_src = fh.read()
            if "simulate" in py_src:
                simulate_found = True
                break
        if not simulate_found:
            self.add("MEDIUM", "edge_case", "backend/", 0,
                     "Нет режима симуляции для разработки без железа",
                     "Добавить simulate=True при отсутствии порта (см. config.py, serial_link.py)")

    def check_documentation(self) -> None:
        """Документация должна покрывать основные разделы."""
        for doc_path, name in ((README, "README.md"), (GUIDE, "GUIDE_RU.md")):
            if not doc_path.exists():
                self.add("MEDIUM", "docs", str(doc_path.relative_to(ROOT)), 0,
                         f"Отсутствует файл документации {name}",
                         f"Создать {name} с описанием установки и использования")
                continue
            with open(doc_path, "r", encoding="utf-8") as fh:
                content = fh.read()
            required_sections = [
                ("установка", "установка"),
                ("калибровк", "калибровка"),
                ("шрифт", "шрифт"),
                ("ошиб", "устранение ошибок"),
                ("апи", "API"),
            ]
            for search_term, display_name in required_sections:
                if search_term.lower() not in content.lower():
                    self.add("LOW", "docs", str(doc_path.relative_to(ROOT)), 0,
                             f"В {name} отсутствует раздел про '{display_name}'",
                             f"Добавить раздел про '{display_name}' в {name}")

    def check_security(self) -> None:
        """Базовая проверка безопасности."""
        main = BACKEND / "main.py"
        if main.exists():
            with open(main, "r", encoding="utf-8") as fh:
                src = fh.read()
            if "allow_origins" not in src and "CORS" not in src:
                self.add("LOW", "security", "backend/main.py", 0,
                         "Нет явной настройки CORS",
                         "Добавить CORSMiddleware для ограничения доступа с других доменов")

    def check_visual_quality(self) -> None:
        """Анализирует SVG-превью на качество отрисовки шрифта."""
        if not VISUAL_CRITIC_AVAILABLE:
            return
        try:
            from backend.layout import LayoutEngine, load_presets
            from backend.fonts import default_font

            presets = {p.id: p for p in load_presets()}
            df = default_font()
            if not df:
                return
            eng = LayoutEngine(presets["notebook_grid_5mm"], df.path)
            test_text = "Привет мир! ABC abc 123."
            res = eng.layout(test_text)

            svg_text = getattr(res, "preview_svg", "") or ""
            if not svg_text:
                return

            report = analyze_svg(svg_text, text=test_text, expected_height_mm=6.0)

            for issue in report.issues:
                self.add(
                    issue.severity, "visual",
                    "preview_svg", 0,
                    f"{issue.check}: {issue.message}",
                    issue.suggestion + (" — " + issue.detail if issue.detail else ""),
                )
        except Exception as exc:
            self.add("LOW", "visual", "preview_svg", 0,
                     f"Не удалось выполнить визуальный анализ: {exc}",
                     "Убедитесь, что 시각ный критик корректно подключён")

    # ------------------------------------------------------------------ #
    #  Отчёт
    # ------------------------------------------------------------------ #

    def run_all(self) -> None:
        self.check_python_syntax()
        self.check_config_defaults()
        self.check_cyrillic_coverage()
        self.check_grbl_buffer_logic()
        self.check_pen_safety()
        self.check_web_interface()
        self.check_api_endpoints()
        self.check_edge_cases()
        self.check_documentation()
        self.check_security()
        self.check_visual_quality()

    def report(self) -> Dict[str, Any]:
        by_severity: Dict[str, List[Dict[str, Any]]] = {}
        for issue in self.issues:
            by_severity.setdefault(issue.severity, []).append({
                "category": issue.category,
                "file": issue.file,
                "line": issue.line,
                "message": issue.message,
                "suggestion": issue.suggestion,
            })
        return {
            "total_issues": len(self.issues),
            "by_severity": {k: len(v) for k, v in by_severity.items()},
            "issues": by_severity,
        }


def main() -> None:
    agent = CriticAgent()
    agent.run_all()
    report = agent.report()

    print("=" * 70)
    print("  КРИТИЧЕСКИЙ АГЕНТ — ОТЧЁТ ПРОЕКТА «ГРАФДЗЕРКАЛО»")
    print("=" * 70)
    print(f"Всего проблем найдено: {report['total_issues']}")
    print()
    for sev, count in report["by_severity"].items():
        print(f"  {sev}: {count}")
    print()

    for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
        issues = report["issues"].get(sev, [])
        if not issues:
            continue
        print(f"──────── {sev} ─────────")
        for i in issues:
            print(f"  [{i['file']}:{i['line']}] {i['category']}: {i['message']}")
            print(f"         → {i['suggestion']}")
        print()

    # Сохраняем JSON-отчёт
    out = ROOT / "critic_report.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"Отчёт сохранён в: {out}")

    if report["by_severity"].get("CRITICAL", 0) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

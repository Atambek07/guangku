#!/usr/bin/env python3
"""
Автоматический тестировщик сервера Графдзеркало.
Проверяет все основные API endpoints и функции.
Запуск: python3 test_plotter_auto.py
"""

import json
import sys
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:8001"
errors = []
passed = []


def test(name, url, method="GET", data=None, expected_status=200):
    global errors, passed
    try:
        if method == "GET":
            req = urllib.request.Request(url)
        else:
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8") if data else None,
                headers={"Content-Type": "application/json"},
                method=method,
            )
        with urllib.request.urlopen(req, timeout=5) as resp:
            status = resp.getcode()
            body = resp.read().decode("utf-8")
            if status == expected_status:
                passed.append(f"✓ {name} ({status})")
            else:
                errors.append(f"✗ {name}: ожидался статус {expected_status}, получен {status}")
    except urllib.error.HTTPError as e:
        errors.append(f"✗ {name}: HTTP {e.code}")
    except Exception as e:
        errors.append(f"✗ {name}: {e}")


def main():
    print("=" * 60)
    print("  АВТОМАТИЧЕСКОЕ ТЕСТИРОВАНИЕ ГРАФДЗЕРКАЛО")
    print("=" * 60)
    print()

    # Тест 1: Главная страница
    test("Главная страница", f"{BASE_URL}/")

    # Тест 2: Шрифты
    test("API шрифты", f"{BASE_URL}/api/fonts")

    # Тест 3: Пресеты
    test("API пресеты", f"{BASE_URL}/api/presets")

    # Тест 4: Статус порта
    test("Статус последовательного порта", f"{BASE_URL}/api/serial/status")

    # Тест 5: Список портов
    test("Список портов", f"{BASE_URL}/api/serial/ports")

    # Тест 6: Разметка текста (конспект)
    test(
        "Разметка текста",
        f"{BASE_URL}/api/layout",
        method="POST",
        data={
            "text": "Привет мир! ABC 123.",
            "preset_id": "notebook_grid_5mm",
            "font_size_mm": 8,
            "line_height_mm": 14,
            "tracking_mm": 1,
            "slant_deg": 0,
        },
    )

    # Тест 7: Разметка пустого текста (должна быть ошибка 400)
    test(
        "Разметка пустого текста (ошибка)",
        f"{BASE_URL}/api/layout",
        method="POST",
        data={"text": "", "preset_id": "notebook_grid_5mm"},
        expected_status=400,
    )

    # Тест 8: Неизвестный пресет (должна быть ошибка 404)
    test(
        "Неизвестный пресет (ошибка)",
        f"{BASE_URL}/api/layout",
        method="POST",
        data={"text": "test", "preset_id": "несуществующий"},
        expected_status=404,
    )

    # Тест 9: Генерация G-code
    test(
        "Генерация G-code",
        f"{BASE_URL}/api/gcode",
        method="POST",
        data={
            "pages": [
                {
                    "page_no": 1,
                    "width_mm": 210,
                    "height_mm": 300,
                    "strokes": [
                        {
                            "points": [
                                {"x": 10, "y": 10},
                                {"x": 50, "y": 10},
                                {"x": 50, "y": 50},
                                {"x": 10, "y": 50},
                                {"x": 10, "y": 10},
                            ],
                            "pen_down": True,
                        }
                    ],
                    "char_count": 4,
                }
            ],
            "job_name": "test",
        },
    )

    # Тест 10: Несуществующий порт (должна быть ошибка)
    test(
        "Подключение к несуществующему порту",
        f"{BASE_URL}/api/serial/connect",
        method="POST",
        data={"port": "/dev/ttynonexistent", "baudrate": 115200},
        expected_status=200,  # connect может вернуть ok=false в теле, но HTTP 200
    )

    # Итог
    print("=" * 60)
    print(f"РЕЗУЛЬТАТ: {len(passed)} прошло, {len(errors)} ошибок")
    print("=" * 60)

    if errors:
        print("\nОШИБКИ:")
        for e in errors:
            print(f"  {e}")
        sys.exit(1)
    else:
        print("\n✓ Все тесты прошли успешно!")


if __name__ == "__main__":
    main()

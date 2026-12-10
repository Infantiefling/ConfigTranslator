"""Интерфейс командной строки транслятора."""

import argparse
import sys
from pathlib import Path

from .translator import translate


def main():
    """Прочитать stdin, записать YAML или вывести причину ошибки."""
    parser = argparse.ArgumentParser(
        description="Перевести конфигурацию из stdin в YAML.",
        allow_abbrev=False,
    )
    parser.add_argument("--output", required=True, type=Path,
                        help="путь к выходному YAML-файлу")
    args = parser.parse_args()

    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        result = translate(source)
        args.output.write_text(result, encoding="utf-8")
    except UnicodeDecodeError:
        parser.exit(1, "Ошибка: входной текст должен быть в UTF-8.\n")
    except (ValueError, OSError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()

"""Сквозные проверки интерфейса командной строки."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SUCCESS = 0


def run_cli(source, *args):
    """Запустить CLI отдельным процессом и передать байты через stdin."""
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src.cli", *args],
        input=source, capture_output=True, cwd=ROOT,
    )


class CliTests(unittest.TestCase):
    """Проверить файл, коды выхода и сообщения CLI."""

    def test_output(self):
        """Прочитать UTF-8 с BOM и записать декодируемый YAML."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "мой результат.yaml")
            source = """msg <- "Привет"; ([ text: #{msg}, points: '(1.5) ])"""
            result = run_cli(source.encode("utf-8-sig"), "--output", path)
            self.assertEqual(result.returncode, SUCCESS, result.stderr)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(result.stderr, b"")
            self.assertEqual(yaml.safe_load(path.read_text(encoding="utf-8")),
                             {"text": "Привет", "points": [1.5]})

    def test_invalid_input(self):
        """Сохранить старый результат при ошибках входного документа."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "result.yaml")
            path.write_text("original", encoding="utf-8")
            for data, message in ((b"1", "Синтаксическая"), (b"#{x}", "'x'"),
                                  (b"\xff", "UTF-8")):
                with self.subTest(data=data):
                    result = run_cli(data, "--output", path)
                    self.assertNotEqual(result.returncode, SUCCESS)
                    self.assertIn(message, result.stderr.decode("utf-8"))
                    self.assertEqual(path.read_text(encoding="utf-8"),
                                     "original")

    def test_arguments(self):
        """Потребовать полный ключ с путём к результату."""
        for args in ([], ["--output"], ["--out", "result.yaml"]):
            with self.subTest(args=args):
                result = run_cli(b"0.0", *args)
                self.assertNotEqual(result.returncode, SUCCESS)
                self.assertIn(b"--output", result.stderr)

    def test_bad_path(self):
        """Сообщить об ошибке записи при отсутствии родительской папки."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "missing", "result.yaml")
            result = run_cli(b'"ok"', "--output", path)
            self.assertNotEqual(result.returncode, SUCCESS)
            self.assertIn("Ошибка", result.stderr.decode("utf-8"))

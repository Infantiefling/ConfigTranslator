"""Проверки двух предметных конфигураций через скрипт Windows."""

import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def translate_example(name):
    """Передать пример через stdin и прочитать результат из YAML-файла."""
    source = (ROOT / "examples" / name).read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "результат.yaml")
        command = [str(ROOT / "run.bat"), "--output", path.name]
        result = subprocess.run(command, input=source, cwd=folder,
                                capture_output=True, check=True)
        if result.stderr:
            raise AssertionError(result.stderr.decode("utf-8"))
        return yaml.safe_load(path.read_text(encoding="utf-8"))


class ExampleTests(unittest.TestCase):
    """Сравнить каждый демонстрационный YAML с полной структурой данных."""

    def test_engine(self):
        """Проверить экран, частоту кадров, гравитацию и порядок сцен."""
        expected = {
            "title": "Орбита",
            "video": {"resolution": {"width": 1920.0, "height": 1080.0},
                      "fps": 60.0},
            "physics": {"gravity": [0.0, -9.81, 0.0]},
            "scenes": ["меню", "станция"],
        }
        self.assertEqual(translate_example("engine.conf"), expected)

    def test_network(self):
        """Проверить адреса узлов, общие параметры сети и пустые маршруты."""
        gateway = "192.168.10.1"
        lan = {"gateway": gateway, "prefix": 24.0,
               "dns": ["192.168.10.53", "192.168.10.54"]}
        expected = {
            "site": "Лаборатория",
            "hosts": [{"name": "router", "address": gateway},
                      {"name": "pc1", "address": "192.168.10.20",
                       "network": lan}],
            "routes": [],
        }
        self.assertEqual(translate_example("network.conf"), expected)

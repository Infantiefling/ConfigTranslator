"""Граничные случаи глубины, форматирования и текстовых значений."""

import unittest

import yaml
from yaml import events

from src.translator import translate


DEPTH = 550


class BoundaryTests(unittest.TestCase):
    """Проверить вложенность и пограничные литералы на выходе."""

    def test_deep_constant(self):
        """Восстановить все пары уровней и скаляр по событиям YAML."""
        source = "x <- " + "'(([ k: " * DEPTH + '"дно"' + "]))" * DEPTH
        result = translate(source + "; #{x}")
        parsed = list(yaml.parse(result))
        kinds = [type(event) for event in parsed]
        opening = [events.SequenceStartEvent, events.MappingStartEvent,
                   events.ScalarEvent]
        closing = [events.MappingEndEvent, events.SequenceEndEvent]
        expected = [events.StreamStartEvent, events.DocumentStartEvent]
        expected += opening * DEPTH + [events.ScalarEvent] + closing * DEPTH
        expected += [events.DocumentEndEvent, events.StreamEndEvent]
        self.assertEqual(kinds, expected)
        scalars = [e.value for e in parsed if type(e) is events.ScalarEvent]
        self.assertEqual(scalars, ["k"] * DEPTH + ["дно"])

    def test_literal_text(self):
        """Сохранить обратную косую черту и синтаксис ссылки внутри строки."""
        value = r"#{x}\n # не комментарий, : [ ]"
        result = translate(f'"{value}"')
        self.assertEqual(yaml.safe_load(result), value)

    def test_numeric_boundaries(self):
        """Сохранить знак нуля и дробь рядом с границей округления float."""
        numbers = ("-0.00", "0.00000000000000000001", "9007199254740993.0")
        for number in numbers:
            with self.subTest(number=number):
                self.assertEqual(yaml.compose(translate(number)).value, number)

    def test_distinct_keys(self):
        """Сохранить регистр и отличить текстовые ключи от логических."""
        result = translate('([ true: "false", A: 1.0, a: -1.0 ])')
        self.assertEqual(yaml.safe_load(result),
                         {"true": "false", "A": 1.0, "a": -1.0})

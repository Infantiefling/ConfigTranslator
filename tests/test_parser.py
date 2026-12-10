"""Проверки синтаксиса варианта 25."""

import unittest

from src.parser import parse


class ParserTests(unittest.TestCase):
    """Проверить допустимые и ошибочные формы языка."""

    def check_invalid(self, samples):
        """Проверить отказ с указанием строки и столбца."""
        location = r"строка \d+, столбец"
        for sample in samples:
            with self.subTest(sample=sample):
                with self.assertRaisesRegex(ValueError, location):
                    parse(sample)

    def test_numbers(self):
        """Принять десятичные числа с разрешёнными знаками и цифрами."""
        for text in ("0.0", "-12.340", "+01.50", "٣.٥"):
            with self.subTest(text=text):
                node, = parse(text).children
                self.assertEqual(node.data, "number")
                self.assertEqual(node.children, [text])

    def test_invalid_numbers(self):
        """Отклонить целые, экспоненты и неверный разделитель."""
        self.check_invalid(("1", ".5", "2.", "1,5", "1x5", "1.5e2", "--1.0"))

    def test_strings(self):
        """Сохранить пустую строку, пробелы и специальные символы."""
        for text in ('""', '"Это строка"', r'"a\b, #{}"'):
            with self.subTest(text=text):
                node, = parse(text).children
                self.assertEqual(node.data, "string")
                self.assertEqual(node.children, [text])

    def test_names(self):
        """Разрешить латинские буквы и цифры только после первой буквы."""
        for name in ("a", "Z", "aB90"):
            with self.subTest(name=name):
                tree = parse(f'{name} <- ""; ([ {name}: #{{{name}}} ])')
                self.assertEqual(tree.children[0].children[0], name)

        for name in ("9abc", "a_b", "имя", "a-b"):
            self.check_invalid((f'{name} <- ""; ""', f'([{name}: ""])',
                                f"#{{{name}}}"))

    def test_nested_collections(self):
        """Разобрать обе коллекции и ссылку на разных уровнях."""
        text = "a <- '(); ([ x: '( ([]) #{a} ), y: ([ z: 1.0 ]) ])"
        declaration, root = parse(text).children
        self.assertEqual(declaration.data, "declaration")
        first, second = root.children
        self.assertEqual(first.children[1].data, "array")
        self.assertEqual(second.children[1].data, "mapping")
        empty, reference = first.children[1].children
        self.assertEqual(empty.children, [])
        self.assertEqual(reference.children, ["a"])

    def test_separators(self):
        """Проверить пробелы, табуляцию и переносы строк в коллекциях."""
        tree = parse(" \n'(\t1.0\r\n2.0  )\n")
        items = tree.children[0].children
        self.assertEqual([item.children[0] for item in items], ["1.0", "2.0"])
        self.check_invalid(("'(1.0, 2.0)", "'(1.0+2.0)", """'("a""b")""",
                            "([x: 1.0 y: 2.0])", "([x: 1.0,])"))

    def test_invalid_structure(self):
        """Отклонить повреждённые объявления, коллекции и ссылки."""
        self.check_invalid(("", " ", "a <- 1.0;", "a <- 1.0 2.0", "#{a",
                            "#{ a }", "([x 1.0])", "'(1.0", "([x: 1.0]",
                            "1.0 2.0", '1.0 a <- "";', '"a\nb"', '"abc'))

    def test_foreign_syntax(self):
        """Отклонить комментарии, операции и посторонние литералы."""
        self.check_invalid(("1.0 + 2.0", "# текст\n1.0", "// hi\n1.0",
                            "true", "null", "[]", "{}", "'abc'", "name"))

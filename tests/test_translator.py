"""Проверки содержимого YAML и ошибок вычисления."""

import unittest

import yaml

from src.translator import translate


class TranslationTests(unittest.TestCase):
    """Сопоставить результат трансляции с ожидаемыми данными."""

    def test_scalars(self):
        """Сохранить типы чисел и строк, включая похожие на YAML слова."""
        cases = (("+01.50", 1.5), ("-٣.٥", -3.5), ('""', ""),
                 ('"true"', "true"), ('"1.0"', "1.0"), ('"Я"', "Я"))
        for source, expected in cases:
            with self.subTest(source=source):
                value = yaml.safe_load(translate(source))
                self.assertEqual(type(value), type(expected))
                self.assertEqual(value, expected)

    def test_exact_decimal(self):
        """Сохранить длинную дробь в выходном десятичном литерале."""
        number = "12345678901234567890123.0000000000123456789000"
        node = yaml.compose(translate(number))
        self.assertEqual(node.tag, "tag:yaml.org,2002:float")
        self.assertEqual(node.value, number)

    def test_empty_collections(self):
        """Получить пустые коллекции отдельно и во вложенном виде."""
        for source, expected in (("'( )", []), ("([ ])", {}),
                                 ("'( '() ([]) )", [[], {}])):
            with self.subTest(source=source):
                self.assertEqual(yaml.safe_load(translate(source)), expected)

    def test_nested_constants(self):
        """Подставить цепочку констант и повторно использовать коллекцию."""
        source = """
            x <- -0.5;
            s <- "да";
            row <- '( #{x} #{s} );
            obj <- ([ yes: #{row}, nested: '(([])) ]);
            copy <- #{obj};
            '( #{copy} ([ value: #{obj} ]) )
        """
        obj = {"yes": [-0.5, "да"], "nested": [{}]}
        self.assertEqual(yaml.safe_load(translate(source)),
                         [obj, {"value": obj}])

    def test_root_reference(self):
        """Вывести значение корневой ссылки без объявлений."""
        result = translate('unused <- 0.0; A <- "ok"; a <- #{A}; #{a}')
        self.assertEqual(yaml.safe_load(result), "ok")

    def test_unknown_constants(self):
        """Отклонить неизвестные, прямые и опережающие ссылки."""
        cases = ("#{x}", 'x <- #{x}; ""', 'x <- #{y}; y <- 1.0; ""',
                 "a <- '(([ b: #{x} ])); 0.0")
        message = "Неизвестная константа"
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, message):
                    translate(source)

    def test_repeated_constant(self):
        """Запретить повторное объявление и указать имя и строку."""
        with self.assertRaisesRegex(ValueError, "Повторное.*'a'.*строка 2"):
            translate('a <- 0.0;\na <- ""; #{a}')

    def test_repeated_key(self):
        """Обнаружить повтор ключа до потери значения."""
        with self.assertRaisesRegex(ValueError, "Повторный ключ 'x'"):
            translate("([ x: 1.0, x: 2.0 ])")

    def test_independent_documents(self):
        """Ограничить видимость имён одним запуском трансляции."""
        translate('x <- "данные"; #{x}')
        with self.assertRaisesRegex(ValueError, "Неизвестная константа 'x'"):
            translate("#{x}")

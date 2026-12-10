"""Синтаксический анализ учебного конфигурационного языка."""

from pathlib import Path

from lark import Lark, UnexpectedInput


GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(GRAMMAR, parser="lalr", maybe_placeholders=False)


def parse(text):
    """Разобрать документ или указать место синтаксической ошибки."""
    try:
        return PARSER.parse(text)
    except UnexpectedInput as error:
        fragment = error.get_context(text).rstrip()
        raise ValueError(
            f"Синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}.\n{fragment}"
        ) from error

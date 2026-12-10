"""Подстановка констант и формирование документа YAML."""

from decimal import Decimal

import yaml
from lark.exceptions import VisitError
from lark.visitors import Transformer_NonRecursive as IterativeTransformer
from yaml import events

from .parser import parse


def name_error(message, name):
    """Составить ошибку с именем и его положением в документе."""
    return ValueError(
        f"{message} '{name}': строка {name.line}, столбец {name.column}."
    )


class Values(IterativeTransformer):
    """Построить значения и запомнить константы одного документа."""

    def __init__(self):
        """Создать пустую таблицу констант."""
        super().__init__()
        self.constants = {}

    def number(self, parts):
        """Прочитать десятичное число с исходной точностью."""
        return Decimal(parts[0])

    def string(self, parts):
        """Снять кавычки, сохранив содержимое строки."""
        return parts[0][1:-1]

    def array(self, items):
        """Вернуть элементы массива в исходном порядке."""
        return items

    def pair(self, parts):
        """Вернуть имя ключа с его позицией и значение."""
        name, value = parts
        return name, value

    def mapping(self, pairs):
        """Собрать словарь и проверить уникальность ключей."""
        result = {}
        for name, value in pairs:
            if name in result:
                raise name_error("Повторный ключ", name)
            result[str(name)] = value
        return result

    def declaration(self, parts):
        """Зарегистрировать константу после вычисления её значения."""
        name, value = parts
        if name in self.constants:
            raise name_error("Повторное объявление константы", name)
        self.constants[name] = value

    def reference(self, parts):
        """Подставить ранее объявленное значение."""
        name, = parts
        if name not in self.constants:
            raise name_error("Неизвестная константа", name)
        return self.constants[name]

    def start(self, parts):
        """Выбрать корень после всех объявлений."""
        return parts[-1]


def yaml_events(root):
    """Обойти коллекции стеком и передать скаляры в PyYAML без округления."""
    yield events.StreamStartEvent()
    yield events.DocumentStartEvent()
    stack = [root]
    while stack:
        value = stack.pop()
        if isinstance(value, list):
            yield events.SequenceStartEvent(None, None, True)
            stack.append(events.SequenceEndEvent())
            stack.extend(reversed(value))
        elif isinstance(value, dict):
            yield events.MappingStartEvent(None, None, True)
            stack.append(events.MappingEndEvent())
            for key in reversed(value):
                stack.extend((value[key], key))
        elif isinstance(value, Decimal):
            yield events.ScalarEvent(None, None, (True, False),
                                     format(value, "f"))
        elif isinstance(value, str):
            yield events.ScalarEvent(None, None, (False, True), value,
                                     style='"')
        else:
            yield value

    yield events.DocumentEndEvent()
    yield events.StreamEndEvent()


def translate(text):
    """Преобразовать исходный текст в YAML с одним корневым значением."""
    tree = parse(text)
    try:
        root = Values().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ValueError):
            raise error.orig_exc from None
        raise

    return yaml.emit(yaml_events(root), allow_unicode=True)

"""Пакет «Контроллеры»: интерфейс IКоманда и три команды.

Команды хранятся в «очередиКоманд» контроллеров оплаты и бронирования.
Логика выполнения упрощена: обращения к платёжному шлюзу и внешним
площадкам заменены заглушками.
"""
from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from typing import List, Optional

from ..model import (Бронирование, ВнешнийКаналOTA, РепозиторийБронирований,
                     ТранзакцияПлатежа)


class IКоманда(ABC):
    """«interface» Команда, которую можно выполнить, отменить и повторить."""

    @abstractmethod
    def выполнить(self) -> bool: ...

    @abstractmethod
    def отменить(self) -> bool: ...

    @abstractmethod
    def повторить(self) -> bool: ...


class КомандаОплаты(IКоманда):
    """Проводит оплату брони через платёжный шлюз (заглушка)."""

    def __init__(self, бронь: Бронирование, сумма: float) -> None:
        self._бронь = бронь
        self._сумма = сумма
        self._выполнена = False

    def выполнить(self) -> bool:
        if self._сумма <= 0:
            return False
        self._бронь.платеж = ТранзакцияПлатежа(
            идПлатежа="PAY-" + uuid.uuid4().hex[:6].upper(),
            сумма=self._сумма,
            временнаяМетка=int(time.time()),
            статусОплаты="Оплачено",
        )
        self._бронь.статусБрони = "Оплачена"
        self._выполнена = True
        return True

    def отменить(self) -> bool:
        if not self._выполнена or self._бронь.платеж is None:
            return False
        self._бронь.платеж.статусОплаты = "Возврат"
        self._бронь.статусБрони = "Отменена"
        self._выполнена = False
        return True

    def повторить(self) -> bool:
        return self.выполнить()


class КомандаБронирования(IКоманда):
    """Сохраняет бронирование в репозитории и закрепляет за ним номер."""

    def __init__(self, бронь: Бронирование, репозиторий: РепозиторийБронирований) -> None:
        self._бронь = бронь
        self._репозиторий = репозиторий

    def выполнить(self) -> bool:
        self._репозиторий.сохранитьБронирование(self._бронь)
        if self._бронь.номер is not None:
            self._бронь.номер.статус = "Забронирован"
        return True

    def отменить(self) -> bool:
        self._бронь.статусБрони = "Отменена"
        if self._бронь.номер is not None:
            self._бронь.номер.статус = "Свободен"
        return True

    def повторить(self) -> bool:
        self._бронь.статусБрони = "Оплачена" if self._бронь.платеж else "Создана"
        return self.выполнить()


class КомандаСинхронизацииOTA(IКоманда):
    """Отправляет изменения квот и цен на внешние площадки (заглушка)."""

    def __init__(self, каналы: List[ВнешнийКаналOTA], данные: str) -> None:
        self._каналы = каналы
        self._данные = данные
        self.отправлено: List[str] = []

    def выполнить(self) -> bool:
        self.отправлено = [к.названиеПлощадки for к in self._каналы]
        return True

    def отменить(self) -> bool:
        self.отправлено = []
        return True

    def повторить(self) -> bool:
        return self.выполнить()

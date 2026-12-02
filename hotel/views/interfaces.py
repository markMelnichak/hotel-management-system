"""Пакет «Представление»: интерфейсы представлений из диаграммы классов."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


class IПредставление(ABC):
    """«interface» Общий интерфейс представления."""

    @abstractmethod
    def отобразить(self, данные: object) -> str: ...

    @abstractmethod
    def обновить(self, данные: object) -> None: ...


class IПредставлениеОтчетов(IПредставление):
    """«interface» Роль «контроллер» → КонтроллерАналитикиИОтчетов."""

    @abstractmethod
    def показатьОтчет(self, отчет) -> str: ...

    @abstractmethod
    def экспортироватьОтчет(self, отчет, формат: str) -> str: ...


class IПредставлениеЦенообразования(IПредставление):
    """«interface» Роль «контроллер» → КонтроллерЦенообразования."""

    @abstractmethod
    def показатьТарифныеПланы(self, тарифы: List) -> str: ...

    @abstractmethod
    def отобразитьПрогнозВыручки(self, прогноз) -> str: ...


class IПредставлениеШахматки(IПредставление):
    """«interface» Роль «контроллер» → КонтроллерНомерногоФонда."""

    @abstractmethod
    def отобразитьШахматку(self, номера: List) -> str: ...

    @abstractmethod
    def подсветитьПроблемныеЗоны(self, список: List) -> None: ...


class IПредставлениеБронирования(IПредставление):
    """«interface» Роль «контроллер» → КонтроллерБронирования."""

    @abstractmethod
    def показатьДоступныеНомера(self, список: List) -> str: ...

    @abstractmethod
    def отобразитьВаучер(self, бронь) -> str: ...

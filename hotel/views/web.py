"""«UI» ВебИнтерфейс — переходы между окнами по диаграмме состояний интерфейса.

Класс отвечает только за маршрутизацию: принимает HTTP-запрос, вызывает
обработчик нужного окна и показывает следующее окно. Все окна создаёт
ФабрикаПредставлений и передаёт сюда.
"""
from __future__ import annotations

import secrets
import threading
from functools import wraps
from typing import Callable, Dict, Optional

from flask import (Flask, Response, abort, redirect, request, session, url_for)
from werkzeug.serving import make_server

from ..model import ПосетительГостиницы, Пользователь
from .screens import РОЛИ


class ВебИнтерфейс:
    """«UI» Отображает окна в браузере и обрабатывает действия пользователя."""

    def __init__(self, окна: Dict[str, object]) -> None:
        self._окна = окна
        self._пользователи: Dict[str, Пользователь] = {}   # активные сессии
        self._сервер = None
        self.приЗавершении: Optional[Callable[[], None]] = None
        self.app = Flask(__name__, template_folder="templates", static_folder="static")
        self.app.secret_key = secrets.token_hex(16)
        self._маршруты()

    # ---------------------------------------------------------- запуск и остановка
    def запустить(self, хост: str = "127.0.0.1", порт: int = 5000) -> None:
        self._сервер = make_server(хост, порт, self.app, threaded=True)
        self._сервер.serve_forever()

    def остановить(self) -> None:
        if self._сервер is not None:
            threading.Thread(target=self._сервер.shutdown, daemon=True).start()

    # ---------------------------------------------------------- сессия
    def _пользователь(self) -> Optional[Пользователь]:
        return self._пользователи.get(session.get("ид", ""))

    def _окно(self, имя: str):
        окно = self._окна[имя]
        окно.пользователь = self._пользователь()
        return окно

    def _толькоПерсонал(self, обработчик):
        @wraps(обработчик)
        def обёртка(*args, **kwargs):
            п = self._пользователь()
            if п is None:
                return redirect(url_for("вход"))
            if isinstance(п, ПосетительГостиницы):
                return redirect(url_for("бронирование"))
            return обработчик(*args, **kwargs)
        return обёртка

    # ---------------------------------------------------------- маршруты = переходы
    def _маршруты(self) -> None:
        app, персонал = self.app, self._толькоПерсонал

        @app.get("/")
        def загрузка():                                    # UI_Загрузка
            return self._окно("загрузка").отобразить()

        @app.route("/login", methods=["GET", "POST"])
        def вход():                                        # UI_Авторизация
            окно = self._окно("авторизация")
            if request.method == "GET":
                return окно.отобразить(request.args.get("error"))
            пользователь, ошибка = окно.войти(request.form.get("login", ""),
                                              request.form.get("password", ""),
                                              request.form.get("role", ""))
            if пользователь is None:                       # «ошибка входа»
                return redirect(url_for("ошибка", text=ошибка))
            session["ид"] = пользователь.идПользователя     # exit / сохранить сессию
            self._пользователи[пользователь.идПользователя] = пользователь
            if isinstance(пользователь, ПосетительГостиницы):
                return redirect(url_for("бронирование"))
            return redirect(url_for("шахматка"))           # «успех входа» → UI_ГлавноеМеню

        @app.get("/error")
        def ошибка():                                      # UI_Ошибка
            return self._окно("ошибка").отобразить(request.args.get("text"))

        # ----- главное меню: шахматка и детали брони
        @app.get("/chessboard")
        @персонал
        def шахматка():
            окно = self._окно("шахматка")
            окно.установитьФильтр(request.args.get("category", ""), request.args.get("mode", "all"),
                                  request.args.get("week", "0"))
            return окно.отобразить()

        @app.get("/chessboard/booking/<booking_id>")
        @персонал
        def детали(booking_id):                             # UI_ДеталиБрони
            return self._окно("детали").отобразить((booking_id, request.args.get("msg", "")))

        @app.post("/chessboard/booking/<booking_id>/<action>")
        @персонал
        def действиеСБронью(booking_id, action):
            окно = self._окно("детали")
            обработчики = {"checkin": окно.подтвердитьЗаезд, "cleaning": окно.назначитьПриоритетнуюУборку,
                           "cancel": окно.отменитьБронь}
            if action not in обработчики:
                abort(404)
            сообщение = обработчики[action](booking_id)
            return redirect(url_for("детали", booking_id=booking_id, msg=сообщение))

        # ----- планирование тарифов
        @app.route("/pricing", methods=["GET", "POST"])
        @персонал
        def тарифы():
            окно = self._окно("ценообразование")
            if request.method == "POST":
                ф = request.form
                окно.рассчитатьЦены(ф.get("strategy", ""), ф.get("horizon", "7"),
                                    ф.get("modifier", "0"), ф.get("channel", ""))
                return redirect(url_for("тарифы"))
            return окно.отобразить()

        @app.get("/pricing/export")
        @персонал
        def экспортМатрицы():
            содержимое = self._окно("ценообразование").экспортироватьМатрицу()
            return Response(содержимое, mimetype="text/csv",
                            headers={"Content-Disposition": "attachment; filename=price_matrix.csv"})

        @app.post("/pricing/ota")
        @персонал
        def выгрузкаOTA():
            self._окно("ценообразование").выгрузитьВOTA()
            return redirect(url_for("тарифы"))

        # ----- отчётность
        @app.route("/reports", methods=["GET", "POST"])
        @персонал
        def отчеты():
            окно = self._окно("отчетность")
            if request.method == "POST":
                окно.сформировать(request.form.get("period", ""))
                return redirect(url_for("отчеты"))
            return окно.отобразить()

        @app.get("/reports/export")
        @персонал
        def экспорт():
            окно = self._окно("отчетность")
            формат = "json" if request.args.get("format") == "json" else "csv"
            содержимое = окно.экспортироватьОтчет(окно.текущийОтчет(), формат)
            return Response(содержимое, mimetype="application/json" if формат == "json" else "text/csv",
                            headers={"Content-Disposition": f"attachment; filename=report.{формат}"})

        # ----- выбор алгоритмов
        @app.get("/algorithms")
        @персонал
        def алгоритмы():
            окно = self._окно("алгоритмы")
            окно.выбратьКатегорию(request.args.get("category", ""))
            return окно.отобразить(request.args.get("details"))

        @app.post("/algorithms/action")
        @персонал
        def действиеСАлгоритмом():
            окно = self._окно("алгоритмы")
            окно.выполнитьДействие(request.form.get("id", ""), request.form.get("action", ""))
            return redirect(url_for("алгоритмы", category=окно.категория))

        @app.post("/algorithms/settings")
        @персонал
        def настройкиАлгоритмов():
            окно = self._окно("алгоритмы")
            окно.применитьНастройки(request.form.get("mode", ""), request.form.get("priority", ""))
            return redirect(url_for("алгоритмы", category=окно.категория))

        # ----- окно посетителя
        @app.route("/booking", methods=["GET", "POST"])
        def бронирование():
            if self._пользователь() is None:
                return redirect(url_for("вход"))
            окно = self._окно("бронирование")
            if request.method == "POST":
                ф = request.form
                окно.найтиНомера(ф.get("checkin", ""), ф.get("checkout", ""), ф.get("guests", "1"),
                                 ф.get("category", ""))
            return окно.отобразить()

        @app.post("/booking/pay")
        def оплата():
            if self._пользователь() is None:
                return redirect(url_for("вход"))
            окно = self._окно("бронирование")
            ф = request.form
            бронь = окно.оформить(ф.get("room", ""), ф.get("name", ""), ф.get("email", ""), ф.get("phone", ""))
            return окно.отобразитьВаучер(бронь) if бронь else окно.отобразить()

        # ----- выход
        @app.get("/logout")
        def выход():                                       # UI_Выход
            п = self._пользователь()
            self._пользователи.pop(session.pop("ид", ""), None)   # закрытие сессии
            return self._окно("выход").отобразить(п.имя if п else None)

        @app.post("/shutdown")
        def завершение():                                  # «закрытие приложения»
            if self.приЗавершении:
                self.приЗавершении()
            return "OK"

        @app.context_processor
        def общие():
            return {"роли": list(РОЛИ)}

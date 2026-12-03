"""Тесты переходов между окнами по диаграмме состояний интерфейса (Flask test client)."""
import unittest

from hotel.app import ПриложениеУправленияОтелем


class ТестПереходов(unittest.TestCase):
    def setUp(self):
        приложение = ПриложениеУправленияОтелем()
        приложение.инициализироватьСистему()
        self.app = приложение.интерфейс.app
        self.app.testing = True
        self.клиент = self.app.test_client()

    def войти(self, роль="Администратор СПиР", логин="admin@hotel.com"):
        return self.клиент.post("/login", data={"login": логин, "password": "1", "role": роль})

    def test_загрузка_и_авторизация(self):
        self.assertEqual(self.клиент.get("/").status_code, 200)            # UI_Загрузка
        self.assertEqual(self.клиент.get("/login").status_code, 200)       # UI_Авторизация

    def test_ошибка_входа(self):
        ответ = self.клиент.post("/login", data={"login": "", "password": "", "role": "Администратор СПиР"})
        self.assertIn("/error", ответ.location)                            # UI_Ошибка
        self.assertIn("Повторить", self.клиент.get(ответ.location).data.decode())

    def test_главное_меню_доступно_после_входа(self):
        self.assertEqual(self.клиент.get("/chessboard").status_code, 302)  # без входа — на авторизацию
        self.assertIn("/chessboard", self.войти().location)
        for адрес in ("/chessboard", "/chessboard?week=1&mode=arrivals", "/pricing", "/pricing/export",
                      "/reports", "/reports/export?format=json", "/algorithms",
                      "/algorithms?category=cleaning&details=route", "/chessboard/booking/10245"):
            self.assertEqual(self.клиент.get(адрес).status_code, 200, адрес)

    def test_посетитель_попадает_в_окно_бронирования(self):
        self.assertIn("/booking", self.войти("Посетитель гостиницы", "guest@mail.ru").location)
        self.клиент.post("/booking", data={"checkin": "2026-11-18", "checkout": "2026-11-20",
                                           "guests": "2", "category": ""})
        ответ = self.клиент.post("/booking/pay", data={"room": "N302", "name": "Иванов Иван",
                                                       "email": "i@mail.ru", "phone": ""})
        self.assertIn("подтверждено", ответ.data.decode())

    def test_алгоритмы_переключают_стратегию(self):
        self.войти()
        self.клиент.post("/algorithms/action", data={"id": "stat", "action": "activate"})
        self.assertIn("Стандартная", self.клиент.get("/pricing").data.decode())
        self.клиент.post("/algorithms/action", data={"id": "compset", "action": "finish_test"})
        ответ = self.клиент.get("/algorithms").data.decode()
        self.assertIn("A/B тест", ответ)

    def test_выход(self):
        self.войти()
        self.assertIn("сеанс завершён", self.клиент.get("/logout").data.decode())   # UI_Выход
        self.assertEqual(self.клиент.get("/chessboard").status_code, 302)


if __name__ == "__main__":
    unittest.main()

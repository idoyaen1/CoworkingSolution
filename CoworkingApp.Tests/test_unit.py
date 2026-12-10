"""Модульные (Unit) тесты бизнес-логики сервиса бронирования и авторизации."""
from datetime import datetime
import os
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock
# Автоматическое подключение папки основного приложения CoworkingApp
APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "CoworkingApp"))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
from services import (  # noqa: E402
    AuthService,
    BookingService,
    ValidationError,
    has_time_overlap,
    hash_password,
    verify_password,
)
class TestSecurityAndTimeHelpers(unittest.TestCase):
    """Тестирование вспомогательных функций хэширования и проверки интервалов."""
    def test_password_hashing_and_verification(self) -> None:
        hashed = hash_password("MyStrongPass1")
        self.assertIn("$", hashed)
        self.assertNotEqual("MyStrongPass1", hashed)
        self.assertTrue(verify_password("MyStrongPass1", hashed))
        self.assertFalse(verify_password("WrongPass", hashed))

    def test_time_overlap_logic(self) -> None:
        s1 = datetime(2026, 12, 10, 10, 0)
        e1 = datetime(2026, 12, 10, 12, 0)

        # Пересекающийся интервал (11:00 - 13:00)
        self.assertTrue(
            has_time_overlap(s1, e1, datetime(2026, 12, 10, 11, 0), datetime(2026, 12, 10, 13, 0))
        )
        # Бронь «стык в стык» (12:00 - 14:00) не считается конфликтом
        self.assertFalse(
            has_time_overlap(s1, e1, datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 14, 0))
        )
        # Непересекающийся интервал (14:00 - 16:00)
        self.assertFalse(
            has_time_overlap(s1, e1, datetime(2026, 12, 10, 14, 0), datetime(2026, 12, 10, 16, 0))
        )
    class TestAuthServiceUnit(unittest.TestCase):
        """Модульные тесты регистрации и авторизации с имитацией репозитория."""
    def setUp(self) -> None:
        self.user_repo = MagicMock()
        self.auth_service = AuthService(self.user_repo)

    def test_register_duplicate_login_raises_error(self) -> None:
        self.user_repo.get_by_login.return_value = SimpleNamespace(id=1, login="arina")
        with self.assertRaises(ValidationError):
            self.auth_service.register("arina", "12345", "Арина Иванова")

    def test_register_short_login_raises_error(self) -> None:
        with self.assertRaises(ValidationError):
            self.auth_service.register("ab", "12345", "Тест")

    def test_login_invalid_password_raises_error(self) -> None:
        stored = hash_password("correct_pass")
        self.user_repo.get_by_login.return_value = SimpleNamespace(
            id=1, login="arina", password_hash=stored
        )
        with self.assertRaises(ValidationError):
            self.auth_service.login("arina", "wrong_pass")
    class TestBookingServiceUnit(unittest.TestCase):
        """Модульные тесты бронирования, отмены и расчёта статистики."""
    def setUp(self) -> None:
        self.resource_repo = MagicMock()
        self.booking_repo = MagicMock()
        self.booking_service = BookingService(self.resource_repo, self.booking_repo)
        self.now = datetime(2026, 12, 10, 9, 0)

    def test_create_booking_conflict_raises_error(self) -> None:
        self.resource_repo.get_by_id.return_value = SimpleNamespace(id=1, is_active=1)
        self.booking_repo.get_active_by_resource.return_value = [
            SimpleNamespace(start_time="2026-12-10 10:00", end_time="2026-12-10 12:00")
        ]

        with self.assertRaises(ValidationError):
            self.booking_service.create_booking(
                user_id=1,
                resource_id=1,
                start_dt=datetime(2026, 12, 10, 11, 0),
                end_dt=datetime(2026, 12, 10, 13, 0),
                now_dt=self.now,
            )

    def test_create_booking_in_past_raises_error(self) -> None:
        with self.assertRaises(ValidationError):
            self.booking_service.create_booking(
                user_id=1,
                resource_id=1,
                start_dt=datetime(2026, 12, 10, 8, 0),
                end_dt=datetime(2026, 12, 10, 9, 0),
                now_dt=self.now,
            )

    def test_cancel_foreign_booking_raises_error(self) -> None:
        self.booking_repo.get_by_id.return_value = SimpleNamespace(
            id=10,
            user_id=1,
            status="active",
            start_time="2026-12-10 14:00",
        )
        with self.assertRaises(ValidationError):
            self.booking_service.cancel_booking(booking_id=10, user_id=2, now_dt=self.now)

    def test_calculate_occupancy_stats(self) -> None:
        # 2 активных ресурса * 12 рабочих часов = 24 часа общего фонда
        self.resource_repo.get_all_active.return_value = [
            SimpleNamespace(id=1, name="Стол № 1", type="Рабочее место"),
            SimpleNamespace(id=2, name="Переговорная", type="Переговорная"),
        ]
        # Забронировано 6 часов из 24 (25.0%)
        self.booking_repo.get_all_with_details.return_value = [
            SimpleNamespace(
                resource_id=1,
                status="active",
                start_time="2026-12-10 10:00",
                end_time="2026-12-10 16:00",
            )
        ]

        stats = self.booking_service.calculate_occupancy_stats("2026-12-10")
        self.assertEqual(stats["total_bookings"], 1)
        self.assertEqual(stats["total_booked_hours"], 6.0)
        self.assertEqual(stats["overall_percent"], 25.0)
if __name__ == "__main__":
    unittest.main()

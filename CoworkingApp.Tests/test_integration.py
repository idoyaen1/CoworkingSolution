"""Интеграционные тесты взаимодействия бизнес-логики с базой данных SQLite."""
from datetime import datetime
import gc
import os
import sys
import tempfile
import unittest

# Подключение папки основного приложения CoworkingApp
APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "CoworkingApp"))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from database import init_database  # noqa: E402
from repositories import BookingRepository, ResourceRepository, UserRepository  # noqa: E402
from services import AuthService, BookingService, ValidationError  # noqa: E402

class TestCoworkingIntegration(unittest.TestCase):
    """Сквозные интеграционные тесты регистрации, бронирования и статистики в SQLite."""

    def setUp(self) -> None:
        fd, self.test_db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

        # Разворачиваем таблицы и стартовый справочник ресурсов в тестовой БД
        init_database(self.test_db_path)

        self.user_repo = UserRepository(self.test_db_path)
        self.resource_repo = ResourceRepository(self.test_db_path)
        self.booking_repo = BookingRepository(self.test_db_path)

        self.auth_service = AuthService(self.user_repo)
        self.booking_service = BookingService(self.resource_repo, self.booking_repo)
        self.now = datetime(2026, 12, 15, 9, 0)

    def tearDown(self) -> None:
        self.user_repo = None
        self.resource_repo = None
        self.booking_repo = None
        self.auth_service = None
        self.booking_service = None
        gc.collect()
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass

    def test_register_and_login_persists_in_sqlite(self) -> None:
        """Проверка сохранения нового пользователя в SQLite и последующего входа."""
        registered = self.auth_service.register("student_ivan", "Secret123", "Иван Петров")
        logged_in = self.auth_service.login("student_ivan", "Secret123")

        reg_id = registered.id if hasattr(registered, "id") else registered
        log_id = logged_in.id if hasattr(logged_in, "id") else logged_in
        self.assertEqual(reg_id, log_id)

    def test_full_booking_lifecycle_and_conflict_protection(self) -> None:
        """Проверка создания брони, блокировки пересечения по времени и отмены."""
        user = self.auth_service.register("arina_dev", "Pass2026", "Арина Феденева")
        user_id = user.id if hasattr(user, "id") else user

        resources = self.resource_repo.get_all_active()
        self.assertGreater(len(resources), 0)
        resource_id = resources[0].id

        # 1. Создаём корректную бронь с 10:00 до 12:00
        created = self.booking_service.create_booking(
            user_id=user_id,
            resource_id=resource_id,
            start_dt=datetime(2026, 12, 15, 10, 0),
            end_dt=datetime(2026, 12, 15, 12, 0),
            now_dt=self.now,
        )
        booking_id = created.id if hasattr(created, "id") else created

        # 2. Попытка забронировать то же место на пересекающееся время (11:00–13:00)
        with self.assertRaises(ValidationError):
            self.booking_service.create_booking(
                user_id=user_id,
                resource_id=resource_id,
                start_dt=datetime(2026, 12, 15, 11, 0),
                end_dt=datetime(2026, 12, 15, 13, 0),
                now_dt=self.now,
            )

        # 3. Отменяем бронь и проверяем, что слот снова освободился
        self.booking_service.cancel_booking(
            booking_id=booking_id,
            user_id=user_id,
            now_dt=self.now,
        )
        rebooked = self.booking_service.create_booking(
            user_id=user_id,
            resource_id=resource_id,
            start_dt=datetime(2026, 12, 15, 11, 0),
            end_dt=datetime(2026, 12, 15, 13, 0),
            now_dt=self.now,
        )
        self.assertIsNotNone(rebooked)

    def test_occupancy_stats_from_real_database(self) -> None:
        """Проверка расчёта дневной статистики загруженности по записям из SQLite."""
        user = self.auth_service.register("resident_01", "Pass2026", "Резидент Коворкинга")
        user_id = user.id if hasattr(user, "id") else user
        resources = self.resource_repo.get_all_active()

        self.booking_service.create_booking(
            user_id=user_id,
            resource_id=resources[0].id,
            start_dt=datetime(2026, 12, 15, 10, 0),
            end_dt=datetime(2026, 12, 15, 13, 0),
            now_dt=self.now,
        )

        stats = self.booking_service.calculate_occupancy_stats("2026-12-15")
        self.assertEqual(stats["total_bookings"], 1)
        self.assertEqual(stats["total_booked_hours"], 3.0)
        self.assertGreater(stats["overall_percent"], 0.0)

if __name__ == "__main__":
    unittest.main()

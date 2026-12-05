"""Бизнес-логика: регистрация, авторизация, проверка пересечений, поиск слотов и статистика."""

from datetime import datetime
import hashlib
import hmac
import os
import sqlite3
from typing import Optional

from repositories import (
    Booking,
    BookingRepository,
    Resource,
    ResourceRepository,
    User,
    UserRepository,
)

DATETIME_FORMAT = "%Y-%m-%d %H:%M"
WORKDAY_HOURS = 12.0  # Рабочее время коворкинга с 09:00 до 21:00


class ValidationError(Exception):
    """Исключение при нарушении правил предметной области."""


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Хэширует пароль алгоритмом SHA-256 с криптографической солью."""
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Проверяет соответствие введённого пароля сохранённому хэшу."""
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    expected_hash = hash_password(password, salt)
    return hmac.compare_digest(expected_hash, stored_hash)


def has_time_overlap(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
) -> bool:
    """
    Проверяет пересечение двух временных интервалов.
    Бронирование «стык в стык» (end_a == start_b) пересечением не считается.
    """
    return start_a < end_b and end_a > start_b


class AuthService:
    """Сервис регистрации и авторизации пользователей."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def register(self, login: str, password: str, full_name: str) -> User:
        login = login.strip()
        full_name = full_name.strip()

        if not login or not password or not full_name:
            raise ValidationError("Все поля регистрации должны быть заполнены.")
        if len(login) < 3:
            raise ValidationError("Логин должен содержать минимум 3 символа.")
        if len(password) < 4:
            raise ValidationError("Пароль должен содержать минимум 4 символа.")

        if self.user_repo.get_by_login(login) is not None:
            raise ValidationError("Пользователь с таким логином уже существует.")

        pwd_hash = hash_password(password)
        created_at = datetime.now().strftime(DATETIME_FORMAT)
        try:
            return self.user_repo.create(login, pwd_hash, full_name, created_at)
        except sqlite3.IntegrityError as exc:
            raise ValidationError("Логин уже занят.") from exc

    def login(self, login: str, password: str) -> User:
        login = login.strip()
        if not login or not password:
            raise ValidationError("Введите логин и пароль.")

        user = self.user_repo.get_by_login(login)
        if user is None or not verify_password(password, user.password_hash):
            raise ValidationError("Неверный логин или пароль.")
        return user


class BookingService:
    """Сервис управления расписанием, бронированиями, поиском слотов и статистикой."""

    def __init__(
        self,
        resource_repo: ResourceRepository,
        booking_repo: BookingRepository,
    ) -> None:
        self.resource_repo = resource_repo
        self.booking_repo = booking_repo

    def create_booking(
        self,
        user_id: int,
        resource_id: int,
        start_dt: datetime,
        end_dt: datetime,
        now_dt: Optional[datetime] = None,
    ) -> Booking:
        """Фича 1: создание бронирования с валидацией и проверкой пересечений."""
        current_time = now_dt or datetime.now()

        if end_dt <= start_dt:
            raise ValidationError("Время окончания должно быть позже времени начала.")
        if start_dt < current_time:
            raise ValidationError("Нельзя оформить бронирование на прошедшее время.")

        resource = self.resource_repo.get_by_id(resource_id)
        if resource is None or not resource.is_active:
            raise ValidationError("Выбранный ресурс недоступен для бронирования.")

        existing_bookings = self.booking_repo.get_active_by_resource(resource_id)
        for existing in existing_bookings:
            ex_start = datetime.strptime(existing.start_time, DATETIME_FORMAT)
            ex_end = datetime.strptime(existing.end_time, DATETIME_FORMAT)
            if has_time_overlap(start_dt, end_dt, ex_start, ex_end):
                raise ValidationError(
                    f"Конфликт времени! Ресурс уже забронирован с {existing.start_time} до {existing.end_time}."
                )

        return self.booking_repo.create(
            user_id=user_id,
            resource_id=resource_id,
            start_time=start_dt.strftime(DATETIME_FORMAT),
            end_time=end_dt.strftime(DATETIME_FORMAT),
        )

    def cancel_booking(
        self,
        booking_id: int,
        user_id: int,
        now_dt: Optional[datetime] = None,
    ) -> None:
        """Фича 1: отмена предстоящей активной брони пользователя."""
        current_time = now_dt or datetime.now()
        booking = self.booking_repo.get_by_id(booking_id)

        if booking is None:
            raise ValidationError("Бронирование не найдено.")
        if booking.user_id != user_id:
            raise ValidationError("Вы можете отменять только собственные бронирования.")
        if booking.status != "active":
            raise ValidationError("Отменить можно только активное бронирование.")

        start_dt = datetime.strptime(booking.start_time, DATETIME_FORMAT)
        if start_dt <= current_time:
            raise ValidationError("Нельзя отменить уже начавшееся или завершённое бронирование.")

        self.booking_repo.update_status(booking_id, "cancelled")

    def find_available_resources(
        self,
        start_dt: datetime,
        end_dt: datetime,
        resource_type: str = "Все",
        min_capacity: int = 1,
        equipment_keyword: str = "",
    ) -> list[Resource]:
        """Фича 2: поиск свободных ресурсов по дате, интервалу и параметрам."""
        if end_dt <= start_dt:
            raise ValidationError("Время окончания должно быть позже времени начала.")

        keyword = equipment_keyword.strip().lower()
        all_resources = self.resource_repo.get_all_active()
        available: list[Resource] = []

        for res in all_resources:
            if resource_type != "Все" and res.type != resource_type:
                continue
            if res.capacity < min_capacity:
                continue
            if keyword and keyword not in res.equipment.lower():
                continue

            active_bookings = self.booking_repo.get_active_by_resource(res.id)
            is_busy = any(
                has_time_overlap(
                    start_dt,
                    end_dt,
                    datetime.strptime(b.start_time, DATETIME_FORMAT),
                    datetime.strptime(b.end_time, DATETIME_FORMAT),
                )
                for b in active_bookings
            )
            if not is_busy:
                available.append(res)

        return available

    def get_schedule_for_date(self, date_prefix: str) -> list[Booking]:
        """Возвращает активные бронирования на указанную дату (YYYY-MM-DD)."""
        all_bookings = self.booking_repo.get_all_with_details()
        return [
            b
            for b in all_bookings
            if b.status == "active" and b.start_time.startswith(date_prefix)
        ]

    def get_user_history(
        self,
        user_id: int,
        status_filter: str = "all",
        now_dt: Optional[datetime] = None,
    ) -> list[Booking]:
        """Фича 3 (часть 1): история посещений пользователя с обновлением прошедших броней."""
        current_time = now_dt or datetime.now()
        bookings = self.booking_repo.get_by_user(user_id)
        result: list[Booking] = []

        for b in bookings:
            end_dt = datetime.strptime(b.end_time, DATETIME_FORMAT)
            if b.status == "active" and end_dt <= current_time:
                self.booking_repo.update_status(b.id, "completed")
                b.status = "completed"

            if status_filter == "all" or b.status == status_filter:
                result.append(b)

        return result

    def calculate_occupancy_stats(self, date_prefix: str) -> dict:
        """Фича 3 (часть 2): статистика загруженности ресурсов коворкинга за выбранный день."""
        resources = self.resource_repo.get_all_active()
        all_bookings = self.booking_repo.get_all_with_details()

        day_bookings = [
            b
            for b in all_bookings
            if b.status in ("active", "completed") and b.start_time.startswith(date_prefix)
        ]

        per_resource: list[dict] = []
        total_booked_hours = 0.0

        for res in resources:
            res_bookings = [b for b in day_bookings if b.resource_id == res.id]
            booked_hours = 0.0
            for b in res_bookings:
                s_dt = datetime.strptime(b.start_time, DATETIME_FORMAT)
                e_dt = datetime.strptime(b.end_time, DATETIME_FORMAT)
                booked_hours += (e_dt - s_dt).total_seconds() / 3600.0

            total_booked_hours += booked_hours
            load_pct = min(100.0, round((booked_hours / WORKDAY_HOURS) * 100.0, 1))
            per_resource.append(
                {
                    "resource_id": res.id,
                    "name": res.name,
                    "type": res.type,
                    "bookings_count": len(res_bookings),
                    "booked_hours": round(booked_hours, 2),
                    "load_percent": load_pct,
                }
            )

        per_resource.sort(key=lambda item: item["load_percent"], reverse=True)
        total_capacity_hours = len(resources) * WORKDAY_HOURS
        overall_pct = (
            round((total_booked_hours / total_capacity_hours) * 100.0, 1)
            if total_capacity_hours > 0
            else 0.0
        )

        return {
            "date": date_prefix,
            "total_bookings": len(day_bookings),
            "total_booked_hours": round(total_booked_hours, 2),
            "overall_percent": overall_pct,
            "resources": per_resource,
        }
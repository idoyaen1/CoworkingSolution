"""Слой доступа к данным (Repository) для работы с таблицами SQLite."""

from dataclasses import dataclass
from typing import Optional

from database import get_connection


@dataclass
class User:
    id: int
    login: str
    password_hash: str
    full_name: str
    created_at: str


@dataclass
class Resource:
    id: int
    name: str
    type: str
    capacity: int
    equipment: str
    is_active: bool


@dataclass
class Booking:
    id: int
    user_id: int
    resource_id: int
    start_time: str
    end_time: str
    status: str
    resource_name: str = ""
    resource_type: str = ""
    user_name: str = ""


class UserRepository:
    """SQL-операции с сущностью Пользователи (users)."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def create(self, login: str, password_hash: str, full_name: str, created_at: str) -> User:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (login, password_hash, full_name, created_at)
                VALUES (?, ?, ?, ?);
                """,
                (login, password_hash, full_name, created_at),
            )
            conn.commit()
            return User(cursor.lastrowid, login, password_hash, full_name, created_at)

    def get_by_login(self, login: str) -> Optional[User]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, login, password_hash, full_name, created_at FROM users WHERE login = ?;",
                (login,),
            ).fetchone()
            if row is None:
                return None
            return User(
                id=row["id"],
                login=row["login"],
                password_hash=row["password_hash"],
                full_name=row["full_name"],
                created_at=row["created_at"],
            )


class ResourceRepository:
    """SQL-операции с сущностью Ресурсы (resources)."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def get_all_active(self) -> list[Resource]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, name, type, capacity, equipment, is_active FROM resources WHERE is_active = 1 ORDER BY id;"
            ).fetchall()
            return [
                Resource(
                    id=r["id"],
                    name=r["name"],
                    type=r["type"],
                    capacity=r["capacity"],
                    equipment=r["equipment"],
                    is_active=bool(r["is_active"]),
                )
                for r in rows
            ]

    def get_by_id(self, resource_id: int) -> Optional[Resource]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, name, type, capacity, equipment, is_active FROM resources WHERE id = ?;",
                (resource_id,),
            ).fetchone()
            if row is None:
                return None
            return Resource(
                id=row["id"],
                name=row["name"],
                type=row["type"],
                capacity=row["capacity"],
                equipment=row["equipment"],
                is_active=bool(row["is_active"]),
            )


class BookingRepository:
    """SQL-операции с сущностью Бронирования (bookings)."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def create(self, user_id: int, resource_id: int, start_time: str, end_time: str) -> Booking:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO bookings (user_id, resource_id, start_time, end_time, status)
                VALUES (?, ?, ?, ?, 'active');
                """,
                (user_id, resource_id, start_time, end_time),
            )
            conn.commit()
            return Booking(
                id=cursor.lastrowid,
                user_id=user_id,
                resource_id=resource_id,
                start_time=start_time,
                end_time=end_time,
                status="active",
            )

    def get_active_by_resource(self, resource_id: int) -> list[Booking]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, user_id, resource_id, start_time, end_time, status
                FROM bookings
                WHERE resource_id = ? AND status = 'active'
                ORDER BY start_time;
                """,
                (resource_id,),
            ).fetchall()
            return [
                Booking(
                    id=r["id"],
                    user_id=r["user_id"],
                    resource_id=r["resource_id"],
                    start_time=r["start_time"],
                    end_time=r["end_time"],
                    status=r["status"],
                )
                for r in rows
            ]

    def get_by_id(self, booking_id: int) -> Optional[Booking]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, user_id, resource_id, start_time, end_time, status FROM bookings WHERE id = ?;",
                (booking_id,),
            ).fetchone()
            if row is None:
                return None
            return Booking(
                id=row["id"],
                user_id=row["user_id"],
                resource_id=row["resource_id"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                status=row["status"],
            )

    def get_by_user(self, user_id: int) -> list[Booking]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT b.id, b.user_id, b.resource_id, b.start_time, b.end_time, b.status,
                       r.name AS resource_name, r.type AS resource_type
                FROM bookings b
                JOIN resources r ON b.resource_id = r.id
                WHERE b.user_id = ?
                ORDER BY b.start_time DESC;
                """,
                (user_id,),
            ).fetchall()
            return [
                Booking(
                    id=r["id"],
                    user_id=r["user_id"],
                    resource_id=r["resource_id"],
                    start_time=r["start_time"],
                    end_time=r["end_time"],
                    status=r["status"],
                    resource_name=r["resource_name"],
                    resource_type=r["resource_type"],
                )
                for r in rows
            ]

    def get_all_with_details(self) -> list[Booking]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT b.id, b.user_id, b.resource_id, b.start_time, b.end_time, b.status,
                       r.name AS resource_name, r.type AS resource_type, u.full_name AS user_name
                FROM bookings b
                JOIN resources r ON b.resource_id = r.id
                JOIN users u ON b.user_id = u.id
                ORDER BY b.start_time;
                """
            ).fetchall()
            return [
                Booking(
                    id=r["id"],
                    user_id=r["user_id"],
                    resource_id=r["resource_id"],
                    start_time=r["start_time"],
                    end_time=r["end_time"],
                    status=r["status"],
                    resource_name=r["resource_name"],
                    resource_type=r["resource_type"],
                    user_name=r["user_name"],
                )
                for r in rows
            ]

    def update_status(self, booking_id: int, new_status: str) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE bookings SET status = ? WHERE id = ?;",
                (new_status, booking_id),
            )
            conn.commit()

"""Точка входа для запуска графического приложения коворкинга."""

from database import MAIN_DB_PATH, init_database
from gui import CoworkingApp
from repositories import BookingRepository, ResourceRepository, UserRepository
from services import AuthService, BookingService


def main() -> None:
    init_database(MAIN_DB_PATH, seed_data=True)

    user_repo = UserRepository(MAIN_DB_PATH)
    resource_repo = ResourceRepository(MAIN_DB_PATH)
    booking_repo = BookingRepository(MAIN_DB_PATH)

    auth_service = AuthService(user_repo)
    booking_service = BookingService(resource_repo, booking_repo)

    app = CoworkingApp(auth_service, booking_service)
    app.mainloop()


if __name__ == "__main__":
    main()

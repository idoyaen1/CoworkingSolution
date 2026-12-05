"""Графический интерфейс (Tkinter) с соблюдением 5 юзабилити-эвристик."""

from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional

from repositories import User
from services import AuthService, BookingService, DATETIME_FORMAT, ValidationError

UI_DATE_FORMAT = "%d.%m.%Y"
UI_TIME_FORMAT = "%H:%M"

STATUS_LABELS = {
    "active": "Активна",
    "completed": "Завершена",
    "cancelled": "Отменена",
}


def parse_ui_datetime(date_str: str, time_str: str) -> datetime:
    """Преобразует дату (ДД.ММ.ГГГГ) и время (ЧЧ:ММ) из полей ввода в datetime."""
    try:
        return datetime.strptime(
            f"{date_str.strip()} {time_str.strip()}",
            f"{UI_DATE_FORMAT} {UI_TIME_FORMAT}",
        )
    except ValueError as exc:
        raise ValidationError("Некорректный формат даты (ДД.ММ.ГГГГ) или времени (ЧЧ:ММ).") from exc


class AuthFrame(ttk.Frame):
    """Окно авторизации и регистрации."""

    def __init__(self, master: tk.Misc, auth_service: AuthService, on_success) -> None:
        super().__init__(master, padding=24)
        self.auth_service = auth_service
        self.on_success = on_success
        self._build_ui()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Коворкинг «Точка Сборки»", font=("Segoe UI", 16, "bold")).pack(pady=(0, 6))
        ttk.Label(self, text="Система бронирования рабочих мест и залов", foreground="#555555").pack(pady=(0, 18))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        # Вкладка 1: Вход
        login_tab = ttk.Frame(notebook, padding=16)
        notebook.add(login_tab, text="Авторизация")

        ttk.Label(login_tab, text="Логин:").pack(anchor="w")
        self.login_entry = ttk.Entry(login_tab, width=34)
        self.login_entry.pack(fill="x", pady=(2, 10))

        ttk.Label(login_tab, text="Пароль:").pack(anchor="w")
        self.password_entry = ttk.Entry(login_tab, show="*", width=34)
        self.password_entry.pack(fill="x", pady=(2, 16))

        ttk.Button(login_tab, text="Войти в систему", command=self._handle_login).pack(fill="x")

        # Вкладка 2: Регистрация
        reg_tab = ttk.Frame(notebook, padding=16)
        notebook.add(reg_tab, text="Регистрация")

        ttk.Label(reg_tab, text="ФИО / Имя:").pack(anchor="w")
        self.reg_name_entry = ttk.Entry(reg_tab, width=34)
        self.reg_name_entry.pack(fill="x", pady=(2, 8))

        ttk.Label(reg_tab, text="Логин (минимум 3 символа):").pack(anchor="w")
        self.reg_login_entry = ttk.Entry(reg_tab, width=34)
        self.reg_login_entry.pack(fill="x", pady=(2, 8))

        ttk.Label(reg_tab, text="Пароль (минимум 4 символа):").pack(anchor="w")
        self.reg_password_entry = ttk.Entry(reg_tab, show="*", width=34)
        self.reg_password_entry.pack(fill="x", pady=(2, 14))

        ttk.Button(reg_tab, text="Зарегистрироваться", command=self._handle_register).pack(fill="x")

    def _handle_login(self) -> None:
        try:
            user = self.auth_service.login(self.login_entry.get(), self.password_entry.get())
            self.on_success(user)
        except ValidationError as err:
            messagebox.showerror("Ошибка авторизации", str(err))

    def _handle_register(self) -> None:
        try:
            user = self.auth_service.register(
                self.reg_login_entry.get(),
                self.reg_password_entry.get(),
                self.reg_name_entry.get(),
            )
            messagebox.showinfo("Успешная регистрация", f"Добро пожаловать, {user.full_name}!")
            self.on_success(user)
        except ValidationError as err:
            messagebox.showerror("Ошибка регистрации", str(err))


class MainWorkspaceFrame(ttk.Frame):
    """Главное рабочее окно с 3 вкладками под 3 бизнес-функции."""

    def __init__(
        self,
        master: tk.Misc,
        user: User,
        booking_service: BookingService,
        on_logout,
    ) -> None:
        super().__init__(master, padding=12)
        self.user = user
        self.booking_service = booking_service
        self.on_logout = on_logout
        self.resources = self.booking_service.resource_repo.get_all_active()

        self._build_header()
        self._build_tabs()
        self._build_status_bar()
        self.refresh_all()

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            header,
            text=f"Пользователь: {self.user.full_name} ({self.user.login})",
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")

        ttk.Button(header, text="Выйти из аккаунта", command=self.on_logout).pack(side="right")

    def _build_tabs(self) -> None:
        # Эвристика 5: Эстетичный и минималистичный дизайн (разделение на 3 вкладки)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.tab_schedule = ttk.Frame(self.notebook, padding=10)
        self.tab_search = ttk.Frame(self.notebook, padding=10)
        self.tab_stats = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_schedule, text="1. Расписание и бронь")
        self.notebook.add(self.tab_search, text="2. Поиск свободных слотов")
        self.notebook.add(self.tab_stats, text="3. История и статистика")

        self._build_schedule_tab()
        self._build_search_tab()
        self._build_stats_tab()

    def _build_status_bar(self) -> None:
        # Эвристика 1: Видимость статуса системы
        self.status_var = tk.StringVar(value="Система готова к работе.")
        ttk.Label(
            self,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=(6, 3),
        ).pack(fill="x", pady=(8, 0))

    # --- ВКЛАДКА 1: ПРОСМОТР РАСПИСАНИЯ И БРОНИРОВАНИЕ ---
    def _build_schedule_tab(self) -> None:
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime(UI_DATE_FORMAT)

        top_bar = ttk.Frame(self.tab_schedule)
        top_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(top_bar, text="Дата расписания (ДД.ММ.ГГГГ):").pack(side="left")
        self.sched_date_var = tk.StringVar(value=tomorrow_str)
        ttk.Entry(top_bar, textvariable=self.sched_date_var, width=14).pack(side="left", padx=6)
        ttk.Button(top_bar, text="Показать расписание", command=self.refresh_schedule).pack(side="left")

        legend = ttk.Frame(top_bar)
        legend.pack(side="right")
        tk.Label(legend, text=" Ваша бронь ", bg="#cce5ff", relief="solid", bd=1).pack(side="left", padx=4)
        tk.Label(legend, text=" Занято другим ", bg="#f8d7da", relief="solid", bd=1).pack(side="left", padx=4)

        columns = ("id", "resource", "type", "start", "end", "owner")
        self.sched_tree = ttk.Treeview(self.tab_schedule, columns=columns, show="headings", height=9)
        self.sched_tree.heading("id", text="ID")
        self.sched_tree.heading("resource", text="Ресурс")
        self.sched_tree.heading("type", text="Тип")
        self.sched_tree.heading("start", text="Начало")
        self.sched_tree.heading("end", text="Окончание")
        self.sched_tree.heading("owner", text="Кем занято")

        self.sched_tree.column("id", width=45, anchor="center")
        self.sched_tree.column("resource", width=210)
        self.sched_tree.column("type", width=120)
        self.sched_tree.column("start", width=110, anchor="center")
        self.sched_tree.column("end", width=110, anchor="center")
        self.sched_tree.column("owner", width=150)

        self.sched_tree.tag_configure("own", background="#cce5ff")
        self.sched_tree.tag_configure("busy", background="#f8d7da")
        self.sched_tree.pack(fill="both", expand=True, pady=(0, 8))

        book_box = ttk.LabelFrame(self.tab_schedule, text="Оформить новое бронирование", padding=10)
        book_box.pack(fill="x")

        ttk.Label(book_box, text="Ресурс:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.resource_names = [f"{r.id}: {r.name} ({r.capacity} чел.)" for r in self.resources]
        self.book_res_combo = ttk.Combobox(book_box, values=self.resource_names, state="readonly", width=36)
        if self.resource_names:
            self.book_res_combo.current(0)
        self.book_res_combo.grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(book_box, text="Дата:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.book_date_var = tk.StringVar(value=tomorrow_str)
        ttk.Entry(book_box, textvariable=self.book_date_var, width=12).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(book_box, text="С (ЧЧ:ММ):").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.book_start_var = tk.StringVar(value="10:00")
        ttk.Entry(book_box, textvariable=self.book_start_var, width=10).grid(row=1, column=1, sticky="w", padx=4, pady=4)

        ttk.Label(book_box, text="До (ЧЧ:ММ):").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        self.book_end_var = tk.StringVar(value="12:00")
        ttk.Entry(book_box, textvariable=self.book_end_var, width=10).grid(row=1, column=3, sticky="w", padx=4, pady=4)

        ttk.Button(book_box, text="Забронировать слот", command=self._handle_create_booking).grid(
            row=1, column=4, padx=10, pady=4
        )

    # --- ВКЛАДКА 2: ПОИСК СВОБОДНЫХ СЛОТОВ ---
    def _build_search_tab(self) -> None:
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime(UI_DATE_FORMAT)

        filter_box = ttk.LabelFrame(self.tab_search, text="Параметры подбора свободного места", padding=10)
        filter_box.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_box, text="Дата:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.search_date_var = tk.StringVar(value=tomorrow_str)
        ttk.Entry(filter_box, textvariable=self.search_date_var, width=12).grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(filter_box, text="С:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.search_start_var = tk.StringVar(value="14:00")
        ttk.Entry(filter_box, textvariable=self.search_start_var, width=8).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(filter_box, text="До:").grid(row=0, column=4, sticky="w", padx=4, pady=4)
        self.search_end_var = tk.StringVar(value="16:00")
        ttk.Entry(filter_box, textvariable=self.search_end_var, width=8).grid(row=0, column=5, padx=4, pady=4)

        ttk.Label(filter_box, text="Тип:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.search_type_combo = ttk.Combobox(
            filter_box,
            values=["Все", "Рабочее место", "Скайп-кабина", "Переговорная"],
            state="readonly",
            width=16,
        )
        self.search_type_combo.current(0)
        self.search_type_combo.grid(row=1, column=1, padx=4, pady=4)

        ttk.Label(filter_box, text="Мин. мест:").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        self.search_cap_var = tk.IntVar(value=1)
        ttk.Spinbox(filter_box, from_=1, to=20, textvariable=self.search_cap_var, width=6).grid(
            row=1, column=3, padx=4, pady=4
        )

        ttk.Label(filter_box, text="Оснащение:").grid(row=1, column=4, sticky="w", padx=4, pady=4)
        self.search_eq_var = tk.StringVar(value="")
        ttk.Entry(filter_box, textvariable=self.search_eq_var, width=18).grid(row=1, column=5, padx=4, pady=4)

        btn_frame = ttk.Frame(filter_box)
        btn_frame.grid(row=2, column=0, columnspan=6, pady=(6, 0), sticky="w")
        ttk.Button(btn_frame, text="Найти свободные варианты", command=self._handle_search_slots).pack(
            side="left", padx=(0, 8)
        )
        # Эвристика 3: Пользовательский контроль и свобода
        ttk.Button(btn_frame, text="Сбросить фильтры", command=self._reset_search_filters).pack(side="left")

        cols = ("id", "name", "type", "capacity", "equipment")
        self.search_tree = ttk.Treeview(self.tab_search, columns=cols, show="headings", height=9)
        self.search_tree.heading("id", text="ID")
        self.search_tree.heading("name", text="Название")
        self.search_tree.heading("type", text="Тип")
        self.search_tree.heading("capacity", text="Вместимость")
        self.search_tree.heading("equipment", text="Оснащение")

        self.search_tree.column("id", width=45, anchor="center")
        self.search_tree.column("name", width=210)
        self.search_tree.column("type", width=120)
        self.search_tree.column("capacity", width=95, anchor="center")
        self.search_tree.column("equipment", width=270)
        self.search_tree.tag_configure("free", background="#d4edda")
        self.search_tree.pack(fill="both", expand=True, pady=(0, 8))

        ttk.Button(
            self.tab_search,
            text="Забронировать выбранный свободный ресурс на указанное время",
            command=self._book_from_search,
        ).pack(anchor="e")

    # --- ВКЛАДКА 3: ИСТОРИЯ ПОСЕЩЕНИЙ И СТАТИСТИКА ---
    def _build_stats_tab(self) -> None:
        hist_frame = ttk.LabelFrame(self.tab_stats, text="Моя история бронирований", padding=8)
        hist_frame.pack(fill="both", expand=True, pady=(0, 8))

        hist_controls = ttk.Frame(hist_frame)
        hist_controls.pack(fill="x", pady=(0, 4))

        ttk.Label(hist_controls, text="Фильтр по статусу:").pack(side="left")
        self.hist_status_combo = ttk.Combobox(
            hist_controls,
            values=["Все", "Активна", "Завершена", "Отменена"],
            state="readonly",
            width=15,
        )
        self.hist_status_combo.current(0)
        self.hist_status_combo.pack(side="left", padx=6)
        self.hist_status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_history())

        ttk.Button(
            hist_controls,
            text="Отменить выбранную активную бронь",
            command=self._handle_cancel_booking,
        ).pack(side="right")

        h_cols = ("id", "resource", "start", "end", "status")
        self.hist_tree = ttk.Treeview(hist_frame, columns=h_cols, show="headings", height=5)
        self.hist_tree.heading("id", text="ID")
        self.hist_tree.heading("resource", text="Ресурс")
        self.hist_tree.heading("start", text="Начало")
        self.hist_tree.heading("end", text="Окончание")
        self.hist_tree.heading("status", text="Статус")

        self.hist_tree.column("id", width=45, anchor="center")
        self.hist_tree.column("resource", width=230)
        self.hist_tree.column("start", width=130, anchor="center")
        self.hist_tree.column("end", width=130, anchor="center")
        self.hist_tree.column("status", width=110, anchor="center")
        self.hist_tree.pack(fill="both", expand=True)

        stat_frame = ttk.LabelFrame(self.tab_stats, text="Статистика загруженности коворкинга (09:00–21:00)", padding=8)
        stat_frame.pack(fill="both", expand=True)

        stat_bar = ttk.Frame(stat_frame)
        stat_bar.pack(fill="x", pady=(0, 4))

        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime(UI_DATE_FORMAT)
        ttk.Label(stat_bar, text="Дата анализа:").pack(side="left")
        self.stat_date_var = tk.StringVar(value=tomorrow_str)
        ttk.Entry(stat_bar, textvariable=self.stat_date_var, width=12).pack(side="left", padx=6)
        ttk.Button(stat_bar, text="Рассчитать статистику", command=self.refresh_stats).pack(side="left")

        self.stat_summary_var = tk.StringVar(value="Общая загруженность: 0%")
        ttk.Label(stat_bar, textvariable=self.stat_summary_var, font=("Segoe UI", 9, "bold")).pack(side="right")

        self.stats_canvas = tk.Canvas(
            stat_frame, height=135, bg="white", highlightthickness=1, highlightbackground="#cccccc"
        )
        self.stats_canvas.pack(fill="both", expand=True)

    # --- ОБРАБОТЧИКИ И ОБНОВЛЕНИЕ ДАННЫХ ---
    def refresh_all(self) -> None:
        self.refresh_schedule()
        self.refresh_history()
        self.refresh_stats()

    def refresh_schedule(self) -> None:
        for item in self.sched_tree.get_children():
            self.sched_tree.delete(item)

        try:
            dt = datetime.strptime(self.sched_date_var.get().strip(), UI_DATE_FORMAT)
        except ValueError:
            messagebox.showerror("Ошибка даты", "Введите дату в формате ДД.ММ.ГГГГ.")
            return

        bookings = self.booking_service.get_schedule_for_date(dt.strftime("%Y-%m-%d"))
        for b in bookings:
            s_ui = datetime.strptime(b.start_time, DATETIME_FORMAT).strftime("%H:%M")
            e_ui = datetime.strptime(b.end_time, DATETIME_FORMAT).strftime("%H:%M")
            is_own = b.user_id == self.user.id
            self.sched_tree.insert(
                "",
                "end",
                values=(b.id, b.resource_name, b.resource_type, s_ui, e_ui, "Вы" if is_own else b.user_name),
                tags=("own" if is_own else "busy",),
            )
        self.status_var.set(f"Расписание на {self.sched_date_var.get()}: активных броней — {len(bookings)}.")

    def _handle_create_booking(self) -> None:
        try:
            resource_id = int(self.book_res_combo.get().split(":", 1)[0])
            start_dt = parse_ui_datetime(self.book_date_var.get(), self.book_start_var.get())
            end_dt = parse_ui_datetime(self.book_date_var.get(), self.book_end_var.get())

            self.booking_service.create_booking(self.user.id, resource_id, start_dt, end_dt)
            self.sched_date_var.set(self.book_date_var.get())
            self.stat_date_var.set(self.book_date_var.get())
            self.refresh_all()
            self.status_var.set("Бронирование успешно создано!")
            messagebox.showinfo("Готово", "Место успешно забронировано.")
        except ValidationError as err:
            messagebox.showwarning("Невозможно забронировать", str(err))

    def _handle_search_slots(self) -> None:
        for item in self.search_tree.get_children():
            self.search_tree.delete(item)

        try:
            start_dt = parse_ui_datetime(self.search_date_var.get(), self.search_start_var.get())
            end_dt = parse_ui_datetime(self.search_date_var.get(), self.search_end_var.get())
            free_resources = self.booking_service.find_available_resources(
                start_dt=start_dt,
                end_dt=end_dt,
                resource_type=self.search_type_combo.get(),
                min_capacity=self.search_cap_var.get(),
                equipment_keyword=self.search_eq_var.get(),
            )
            for res in free_resources:
                self.search_tree.insert(
                    "",
                    "end",
                    values=(res.id, res.name, res.type, res.capacity, res.equipment),
                    tags=("free",),
                )
            self.status_var.set(f"Найдено свободных ресурсов: {len(free_resources)}.")
        except ValidationError as err:
            messagebox.showwarning("Ошибка поиска", str(err))

    def _reset_search_filters(self) -> None:
        self.search_type_combo.current(0)
        self.search_cap_var.set(1)
        self.search_eq_var.set("")
        for item in self.search_tree.get_children():
            self.search_tree.delete(item)
        self.status_var.set("Фильтры поиска сброшены.")

    def _book_from_search(self) -> None:
        selected = self.search_tree.selection()
        if not selected:
            messagebox.showinfo("Выбор ресурса", "Выберите свободный ресурс в таблице результатов.")
            return
        values = self.search_tree.item(selected[0], "values")
        resource_id = int(values[0])

        try:
            start_dt = parse_ui_datetime(self.search_date_var.get(), self.search_start_var.get())
            end_dt = parse_ui_datetime(self.search_date_var.get(), self.search_end_var.get())
            self.booking_service.create_booking(self.user.id, resource_id, start_dt, end_dt)
            self._handle_search_slots()
            self.refresh_all()
            messagebox.showinfo("Успех", f"Ресурс «{values[1]}» успешно забронирован!")
        except ValidationError as err:
            messagebox.showwarning("Ошибка бронирования", str(err))

    def refresh_history(self) -> None:
        for item in self.hist_tree.get_children():
            self.hist_tree.delete(item)

        filter_map = {"Все": "all", "Активна": "active", "Завершена": "completed", "Отменена": "cancelled"}
        status_code = filter_map.get(self.hist_status_combo.get(), "all")
        history = self.booking_service.get_user_history(self.user.id, status_code)

        for b in history:
            s_ui = datetime.strptime(b.start_time, DATETIME_FORMAT).strftime("%d.%m.%Y %H:%M")
            e_ui = datetime.strptime(b.end_time, DATETIME_FORMAT).strftime("%d.%m.%Y %H:%M")
            self.hist_tree.insert(
                "",
                "end",
                values=(b.id, b.resource_name, s_ui, e_ui, STATUS_LABELS.get(b.status, b.status)),
            )

    def _handle_cancel_booking(self) -> None:
        selected = self.hist_tree.selection()
        if not selected:
            messagebox.showinfo("Выбор записи", "Выберите бронирование в таблице истории.")
            return
        booking_id = int(self.hist_tree.item(selected[0], "values")[0])

        # Эвристика 4: Предотвращение ошибок (подтверждение перед отменой)
        if not messagebox.askyesno("Подтверждение отмены", f"Вы уверены, что хотите отменить бронь #{booking_id}?"):
            return

        try:
            self.booking_service.cancel_booking(booking_id, self.user.id)
            self.refresh_all()
            self.status_var.set(f"Бронирование #{booking_id} отменено.")
            messagebox.showinfo("Отменено", "Бронирование успешно отменено, слот снова свободен.")
        except ValidationError as err:
            messagebox.showwarning("Ошибка отмены", str(err))

    def refresh_stats(self) -> None:
        try:
            dt = datetime.strptime(self.stat_date_var.get().strip(), UI_DATE_FORMAT)
        except ValueError:
            messagebox.showerror("Ошибка даты", "Введите дату в формате ДД.ММ.ГГГГ.")
            return

        stats = self.booking_service.calculate_occupancy_stats(dt.strftime("%Y-%m-%d"))
        self.stat_summary_var.set(
            f"Броней: {stats['total_bookings']} | Занято часов: {stats['total_booked_hours']} | "
            f"Общая загруженность: {stats['overall_percent']}%"
        )
        self._draw_stats_chart(stats["resources"])

    def _draw_stats_chart(self, resources_stats: list[dict]) -> None:
        self.stats_canvas.delete("all")
        y = 14
        bar_max_width = 360

        for item in resources_stats:
            name = item["name"][:28]
            pct = item["load_percent"]
            hours = item["booked_hours"]

            self.stats_canvas.create_text(10, y + 8, anchor="w", text=name, font=("Segoe UI", 8))
            self.stats_canvas.create_rectangle(210, y, 210 + bar_max_width, y + 16, fill="#eeeeee", outline="#cccccc")
            fill_width = int((pct / 100.0) * bar_max_width)
            if fill_width > 0:
                self.stats_canvas.create_rectangle(210, y, 210 + fill_width, y + 16, fill="#4a90e2", outline="")
            self.stats_canvas.create_text(
                210 + bar_max_width + 10,
                y + 8,
                anchor="w",
                text=f"{pct}% ({hours} ч.)",
                font=("Segoe UI", 8, "bold"),
            )
            y += 23


class CoworkingApp(tk.Tk):
    """Корневое окно приложения коворкинга."""

    def __init__(self, auth_service: AuthService, booking_service: BookingService) -> None:
        super().__init__()
        self.title("Коворкинг — Система бронирования и аналитики")
        self.geometry("840x580")
        self.minsize(780, 520)

        self.auth_service = auth_service
        self.booking_service = booking_service
        self.current_frame: Optional[ttk.Frame] = None
        self.show_auth()

    def show_auth(self) -> None:
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = AuthFrame(self, self.auth_service, on_success=self.show_workspace)
        self.current_frame.pack(fill="both", expand=True)

    def show_workspace(self, user: User) -> None:
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = MainWorkspaceFrame(
            self,
            user=user,
            booking_service=self.booking_service,
            on_logout=self.show_auth,
        )
        self.current_frame.pack(fill="both", expand=True)

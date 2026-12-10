"""Tkinter client for the sports complex database."""
import csv
from datetime import date
import json
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from confirmation import HEADING, save_confirmation
from database import DB_PATH, PRESETS, STATUSES, SportsComplexDB

C = json.loads(Path(__file__).with_name("theme.json").read_text(encoding="utf-8"))
TABLE_LABELS = {"Секции": "sections", "Записи": "bookings"}
BOOKING_COLUMNS = ("№", "Студент", "Секция", "Дата", "Статус")
SECTION_COLUMNS = ("№", "Секция", "Тренер", "Мест")
ERRORS = (ValueError, sqlite3.Error, OSError, UnicodeError, OverflowError, csv.Error)
STUDENT = "Анна Орлова"


class App(tk.Tk):
    def __init__(self, path=DB_PATH):
        super().__init__()
        self.title("Спорткомплекс МГТУ")
        self.geometry("1200x720")
        self.minsize(1000, 620)
        self.configure(bg=C["bg"])
        self.db = SportsComplexDB(path)
        self.role = None
        self.current = None
        self.protocol("WM_DELETE_WINDOW", self.exit)
        self.configure_styles()
        self.status = tk.StringVar()
        self.configure(menu=self.make_menu())
        self.page = ttk.Frame(self)
        self.page.pack(fill="both", expand=True)
        self.open_db(path)

    def configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=C["bg"], foreground=C["ink"], font=("Arial", 12))
        # Tk's native macOS buttons draw their own bezel. Use clam for both
        # the sidebar and the workspace so their fills follow the Figma palette.
        style.configure("TButton", background=C["surface"], foreground=C["ink"],
                        padding=(14, 8), bordercolor=C["line"], lightcolor=C["surface"],
                        darkcolor=C["surface"], focuscolor=C["accent"], focusthickness=1)
        style.map("TButton",
                  background=[("disabled", C["stripe"]), ("pressed", C["line"]), ("active", C["soft"])],
                  foreground=[("disabled", C["muted"])])
        style.configure("Primary.TButton", background=C["accent"], foreground=C["surface"],
                        bordercolor=C["accent"], lightcolor=C["accent"], darkcolor=C["accent"],
                        focuscolor=C["surface"])
        style.map("Primary.TButton",
                  background=[("disabled", C["stripe"]), ("pressed", "#004A43"), ("active", "#005C52")],
                  foreground=[("disabled", C["muted"])],
                  bordercolor=[("disabled", C["line"])],
                  lightcolor=[("disabled", C["stripe"])], darkcolor=[("disabled", C["stripe"])])
        for name, background in (("Nav", C["nav"]), ("NavActive", C["navActive"])):
            style.configure(f"{name}.TButton", background=background, foreground=C["surface"],
                            borderwidth=0, bordercolor=background, lightcolor=background, darkcolor=background,
                            padding=(12, 9), anchor="w", focuscolor=C["navText"])
            style.map(f"{name}.TButton",
                      background=[("pressed", C["accent"]), ("active", C["navActive"])])
        style.configure("TEntry", padding=7, fieldbackground=C["surface"], bordercolor=C["line"])
        style.configure("TCombobox", padding=6, fieldbackground=C["surface"], bordercolor=C["line"])
        style.map("TCombobox", fieldbackground=[("readonly", C["surface"])])
        style.configure("Treeview", background=C["surface"], fieldbackground=C["surface"], rowheight=36,
                        bordercolor=C["line"])
        style.configure("Treeview.Heading", padding=(7, 9), background=C["soft"], font=("Arial", 11, "bold"))
        style.map("Treeview", background=[("selected", C["accent"])], foreground=[("selected", "#FFFFFF")])
        style.configure("Title.TLabel", font=("Arial", 25, "bold"))
        style.configure("Subtitle.TLabel", foreground=C["muted"])
        style.configure("Surface.TFrame", background=C["surface"])
        for name, font, color in (
            ("Card", ("Arial", 12), C["ink"]),
            ("CardTitle", ("Arial", 17, "bold"), C["ink"]),
            ("CardLabel", ("Arial", 11), C["muted"]),
            ("DocumentTitle", ("Arial", 23, "bold"), C["ink"]),
        ):
            style.configure(f"{name}.TLabel", background=C["surface"], foreground=color, font=font)
        for name, bg, fg in (("Confirmed", "soft", "accent"), ("Pending", "pendingBg", "pending"),
                             ("Cancelled", "stripe", "muted")):
            style.configure(f"{name}.TLabel", background=C[bg], foreground=C[fg], padding=(10, 5))
        style.configure("Error.TLabel", foreground=C["error"], background=C["errorBg"], padding=(10, 6))

    def make_menu(self):
        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="Открыть базу SQLite…", command=self.choose_db)
        file_menu.add_command(label="Сменить роль", command=self.login)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.exit)
        menu.add_cascade(label="Файл", menu=file_menu)
        return menu

    def choose_db(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("SQLite", "*.db *.sqlite *.sqlite3"), ("Все файлы", "*")])
        if path:
            self.open_db(path)

    def open_db(self, path):
        replacement = SportsComplexDB(path)
        try:
            replacement.connect()
        except ERRORS as exc:
            if self.db.conn is None:
                self.login(f"Не удалось открыть базу: {exc}")
            else:
                messagebox.showerror("База данных", str(exc), parent=self)
            return
        self.db.close()
        self.db = replacement
        self.login()

    def exit(self):
        self.db.close()
        self.destroy()

    def clear(self):
        for widget in self.page.winfo_children():
            widget.destroy()
        self.status.set("")

    def login(self, error=""):
        self.role = None
        self.clear()
        brand = tk.Frame(self.page, width=405, background=C["nav"])
        brand.pack(side="left", fill="y")
        brand.pack_propagate(False)
        tk.Label(brand, text="СМ", bg=C["accent"], fg="white", padx=12, pady=8,
                 font=("Arial", 17, "bold")).pack(anchor="w", padx=34, pady=(38, 22))
        tk.Label(brand, text="Спорткомплекс", bg=C["nav"], fg="white",
                 font=("Arial", 31, "bold")).pack(anchor="w", padx=34)
        tk.Label(brand, text="МГТУ им. Баумана", bg=C["nav"], fg=C["navText"],
                 font=("Arial", 19)).pack(anchor="w", padx=34, pady=(6, 24))
        panel = ttk.Frame(self.page, padding=(40, 30))
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Вход в систему", style="Title.TLabel").pack(anchor="w", pady=(48, 6))
        ttk.Label(panel, text="Выберите свою роль", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 20))
        if self.db.conn is None:
            ttk.Label(panel, text=error or "Откройте базу SQLite.", style="Error.TLabel", wraplength=500).pack(pady=8)
            self.button(panel, "Открыть базу SQLite…", self.choose_db, True).pack(anchor="w")
            return
        for role, description, button_label in (
            ("Студент", "Выбор секции и отслеживание заявки", "Войти как студент"),
            ("Сотрудник спорткомплекса", "Обработка заявок и анализ загрузки секций", "Войти как сотрудник"),
        ):
            card = self.surface(panel)
            ttk.Label(card, text=role, style="CardTitle.TLabel").pack(anchor="w")
            ttk.Label(card, text=description, style="CardLabel.TLabel").pack(anchor="w", pady=(5, 10))
            self.button(card, button_label, lambda choice=role: self.enter(choice),
                        role == "Студент").pack(anchor="w")

    def enter(self, role):
        self.role = role
        self.navigate("Главная")

    def button(self, box, title, action, primary=False):
        return ttk.Button(box, text=title, command=action, style="Primary.TButton" if primary else "TButton")

    def surface(self, parent):
        card = ttk.Frame(parent, style="Surface.TFrame", padding=(18, 14), relief="solid", borderwidth=1)
        card.pack(fill="x", pady=(0, 12))
        return card

    def metrics(self, parent, labels):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(8, 14))
        values = []
        for label in labels:
            tile = ttk.Frame(bar, style="Surface.TFrame", padding=(12, 8))
            tile.pack(side="left", fill="x", expand=True, padx=(0, 8))
            ttk.Label(tile, text=label, style="CardLabel.TLabel").pack(anchor="w")
            value = ttk.Label(tile, text="—", style="CardTitle.TLabel")
            value.pack(anchor="w", pady=(4, 0))
            values.append(value)
        return values

    def actions(self, parent, *items, primary=None):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(12, 12))
        for label, action in items:
            self.button(bar, label, action, label == primary).pack(side="left", padx=(0, 8))
        return bar

    def navigate(self, name, argument=None, notice=""):
        if self.role is None:
            return
        self.clear()
        self.current = name
        staff = self.role != "Студент"
        routes = {
            "Главная": self.home,
            "Секции": self.sections_view,
            "Журнал записей" if staff else "Мои записи": self.bookings_view,
        }
        if staff:
            routes.update({"Загрузка секций": self.load_view, "SQL-запросы": self.sql_view,
                           "Импорт и экспорт": self.transfer_view})
        record_views = ("Карточка записи", "Изменить запись", "Отмена записи",
                        "Подтверждение записи", "Документ сохранён")
        active = self.booking_list() if name in record_views else name
        if name == "Новая запись" and not staff:
            active = "Секции"
        sidebar = tk.Frame(self.page, width=220, background=C["nav"])
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        logo = tk.Frame(sidebar, bg=C["nav"])
        logo.pack(fill="x", padx=16, pady=(22, 12))
        tk.Label(logo, text="СМ", bg=C["accent"], fg="white", padx=6, pady=7,
                 font=("Arial", 13, "bold")).pack(side="left", padx=(0, 9))
        brand = tk.Frame(logo, bg=C["nav"])
        brand.pack(side="left")
        tk.Label(brand, text="Спорткомплекс", bg=C["nav"], fg="white",
                 font=("Arial", 12, "bold")).pack(anchor="w")
        tk.Label(brand, text="МГТУ им. Баумана", bg=C["nav"], fg=C["navText"],
                 font=("Arial", 10)).pack(anchor="w")
        tk.Label(sidebar, text=self.role.upper(), bg=C["nav"], fg=C["navText"],
                 font=("Arial", 8, "bold"), anchor="w", padx=18).pack(fill="x", pady=(4, 15))
        for route in routes:
            button_style = "NavActive.TButton" if route == active else "Nav.TButton"
            ttk.Button(sidebar, text=route, style=button_style,
                       command=lambda selected=route: self.navigate(selected)).pack(fill="x", padx=10, pady=2)
        ttk.Button(sidebar, text="Сменить роль", style="NavActive.TButton",
                   command=self.login).pack(side="bottom", fill="x", padx=10, pady=14)
        body = ttk.Frame(self.page, padding=(28, 22))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Рабочее место сотрудника" if staff else f"Личный кабинет  /  {STUDENT}",
                  style="Subtitle.TLabel").pack(anchor="w")
        ttk.Label(body, text=name, style="Title.TLabel").pack(anchor="w", pady=(4, 8))
        ttk.Separator(body).pack(fill="x", pady=(0, 12))
        ttk.Label(body, textvariable=self.status, style="Subtitle.TLabel", wraplength=710).pack(
            side="bottom", anchor="w", pady=(9, 0))
        handlers = {**routes, "Новая запись": self.form_view, "Изменить запись": self.form_view,
                    "Карточка записи": self.card_view, "Отмена записи": self.cancel_view,
                    "Подтверждение записи": self.document_view, "Документ сохранён": self.document_saved}
        self.status.set(notice)
        try:
            handlers[name](body, argument)
        except ERRORS as exc:
            self.status.set(f"Ошибка: {exc}")

    def home(self, box, _):
        staff = self.role != "Студент"
        if staff:
            rows = self.db.bookings()
            pending = sum(row[4] == STATUSES[0] for row in rows)
            confirmed = sum(row[4] == STATUSES[1] for row in rows)
            counts = self.metrics(box, ("Заявки", "Подтверждено", "Секции"))
            for metric, value in zip(counts, (f"{pending} на рассмотрении", confirmed, len(self.db.sections()))):
                metric.configure(text=value)
            self.actions(box, ("Журнал записей", lambda: self.navigate("Журнал записей")),
                         ("Загрузка секций", lambda: self.navigate("Загрузка секций")),
                         primary="Журнал записей")
        else:
            rows = self.db.bookings(STUDENT)
            card = self.surface(box)
            ttk.Label(card, text="Запись на секцию", style="CardTitle.TLabel").pack(anchor="w")
            latest = max(rows, key=lambda row: row[0]) if rows else None
            summary = {
                STATUSES[0]: "Заявка на рассмотрении",
                STATUSES[1]: "Запись подтверждена",
                STATUSES[2]: "Запись отменена",
            }
            ttk.Label(card, text=summary.get(latest[4], "Нет заявок") if latest else "Нет заявок",
                      style="CardLabel.TLabel").pack(anchor="w", pady=(6, 0))
            self.actions(card, ("Записаться на секцию", lambda: self.navigate("Новая запись")),
                         ("Мои записи", lambda: self.navigate("Мои записи")),
                         primary="Мои записи" if latest else "Записаться на секцию")

    def tree(self, parent, columns):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(4, 0))
        tree = ttk.Treeview(frame, show="headings", selectmode="browse")
        vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        tree.tag_configure("odd", background=C["stripe"])
        self.columns(tree, columns)
        return tree

    def columns(self, tree, columns, sort=None):
        keys = [str(i) for i in range(len(columns))]
        tree.configure(columns=keys)
        for i, label in enumerate(columns):
            tree.heading(keys[i], text=label, command=(lambda index=i: sort(index)) if sort else "")
            tree.column(keys[i], width=66 if label in ("№", "Мест") else 140, minwidth=62, anchor="w")

    def fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for i, row in enumerate(rows):
            tree.insert("", "end", values=tuple("—" if v is None else v for v in row),
                        tags=("odd",) if i % 2 else ())

    def list_view(self, box, columns, rows, is_booking):
        toolbar = ttk.Frame(box)
        toolbar.pack(fill="x", pady=(8, 10))
        query, section, state = tk.StringVar(), tk.StringVar(value="Все секции"), tk.StringVar(value="Все статусы")
        ttk.Label(toolbar, text="Поиск").pack(side="left", padx=(0, 5))
        ttk.Entry(toolbar, textvariable=query, width=20).pack(side="left", padx=(0, 8))
        if is_booking:
            names = tuple(row[1] for row in self.db.sections())
            for var, opts in ((section, ("Все секции", *names)), (state, ("Все статусы", *STATUSES))):
                ttk.Combobox(toolbar, state="readonly", textvariable=var, values=opts, width=16).pack(side="left", padx=(0, 8))
        order = [0, False]

        def refresh(*_):
            selected = []
            for row in rows:
                if query.get().strip().casefold() not in " ".join(str(item) for item in row).casefold():
                    continue
                if is_booking and (section.get() not in ("Все секции", row[2])
                                   or state.get() not in ("Все статусы", row[4])):
                    continue
                selected.append(row)
            col, reverse = order
            def value(row):
                cell = row[col]
                return (cell is None, cell if isinstance(cell, int) else str(cell).casefold())
            self.fill(table, sorted(selected, key=value, reverse=reverse))
            count.set(f"Показано: {len(selected)} из {len(rows)}" if selected else
                      "Ничего не найдено. Измените условия или нажмите «Сбросить».")

        def sort(index):
            order[:] = [index, index == order[0] and not order[1]]
            refresh()
            for i, label in enumerate(columns):
                marker = (" ↓" if order[1] else " ↑") if i == index else ""
                table.heading(str(i), text=label + marker)

        def reset():
            query.set("")
            section.set("Все секции")
            state.set("Все статусы")

        self.button(toolbar, "Сбросить", reset).pack(side="left")
        if is_booking:
            self.actions(box, ("Открыть запись", lambda: open_selected()),
                         ("Новая запись", lambda: self.navigate("Новая запись")),
                         primary="Новая запись" if self.role == "Студент" and not rows else None)
        else:
            self.actions(box, ("Записаться на секцию", lambda: self.navigate("Новая запись", selected_id())),
                         ("Обновить", lambda: self.navigate("Секции")),
                         primary="Записаться на секцию" if self.role == "Студент" else None)
        count = tk.StringVar()
        ttk.Label(box, textvariable=count, style="Subtitle.TLabel").pack(side="bottom", anchor="w")
        table = self.tree(box, columns)
        self.columns(table, columns, sort)

        def selected_id():
            selection = table.selection()
            return int(table.item(selection[0], "values")[0]) if selection else None

        def open_selected(_=None):
            item = selected_id()
            if item is None:
                self.status.set("Выберите запись в таблице.")
            else:
                self.navigate("Карточка записи", item)

        if is_booking:
            table.bind("<Double-1>", open_selected)
        for var in (query, section, state):
            var.trace_add("write", refresh)
        table.heading("0", text=columns[0] + " ↑")
        refresh()

    def sections_view(self, box, _):
        self.list_view(box, SECTION_COLUMNS, self.db.sections(), False)

    def bookings_view(self, box, _):
        student = STUDENT if self.role == "Студент" else None
        self.list_view(box, BOOKING_COLUMNS, self.db.bookings(student), True)

    def booking_list(self):
        return "Мои записи" if self.role == "Студент" else "Журнал записей"

    def record_details(self, record_id):
        row = self.db.booking(record_id)
        if row is None or (self.role == "Студент" and row[0] != STUDENT):
            raise ValueError("Запись недоступна.")
        student, section, day, status = row
        related = next((item for item in self.db.sections() if item[0] == section), None)
        fields = (
            ("Студент", student),
            ("Секция", related[1] if related else "—"),
            ("Тренер", related[2] if related and related[2] else "—"),
            ("Дата занятия", day or "—"),
        )
        return fields, status

    def detail_rows(self, parent, fields):
        for label, value in fields:
            ttk.Separator(parent).pack(fill="x", pady=(8, 0))
            row = ttk.Frame(parent, style="Surface.TFrame")
            row.pack(fill="x", pady=(8, 0))
            ttk.Label(row, text=label, width=22, style="CardLabel.TLabel").pack(side="left", anchor="n")
            ttk.Label(row, text=value, wraplength=440, style="Card.TLabel").pack(side="left")

    def card_view(self, box, record_id):
        fields, status = self.record_details(record_id)
        ttk.Label(box, text=f"{self.booking_list()}  /  Запись №{record_id}",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(0, 10))
        card = self.surface(box)
        banner = ttk.Frame(card, style="Surface.TFrame")
        banner.pack(fill="x")
        ttk.Label(banner, text=f"Запись №{record_id}", style="CardTitle.TLabel").pack(side="left")
        style = dict(zip(STATUSES, ("Pending", "Confirmed", "Cancelled")))
        ttk.Label(banner, text=status, style=style.get(status, "Cancelled") + ".TLabel").pack(side="right")
        self.detail_rows(card, fields)
        history = self.db.history(record_id) or [status]
        event = {
            STATUSES[0]: "заявка отправлена",
            STATUSES[1]: "подтверждена сотрудником",
            STATUSES[2]: "отменена сотрудником",
        }
        ttk.Label(card, text="История: " + " → ".join(event.get(item, item) for item in history),
                  style="CardLabel.TLabel", wraplength=650).pack(anchor="w", pady=(14, 0))
        items = [("К списку записей" if self.role == "Студент" else "К журналу",
                  lambda: self.navigate(self.booking_list()))]
        primary = None
        if self.role == "Студент" and status == STATUSES[1]:
            primary = "Посмотреть подтверждение"
            items.append((primary, lambda: self.navigate("Подтверждение записи", record_id)))
        elif self.role != "Студент":
            items.append(("Изменить запись", lambda: self.navigate("Изменить запись", record_id)))
            if status == STATUSES[0]:
                primary = "Изменить запись"
            elif status == STATUSES[1]:
                primary = "Загрузка секций"
                items.extend([
                    ("Отменить запись", lambda: self.navigate("Отмена записи", record_id)),
                    (primary, lambda: self.navigate("Загрузка секций", fields[-1][1])),
                ])
            items.append(("Удалить…", lambda: self.delete(record_id)))
        self.actions(box, *items, primary=primary)

    def cancel_view(self, box, record_id):
        if self.role == "Студент":
            raise ValueError("Отмена доступна сотруднику.")
        fields, status = self.record_details(record_id)
        if status != STATUSES[1]:
            raise ValueError("Можно отменить только подтверждённую запись.")
        card = self.surface(box)
        ttk.Label(card, text=f"Отменить запись №{record_id}?", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text="Место освободится. Студент увидит статус «Отменена».",
                  style="CardLabel.TLabel").pack(anchor="w", pady=8)
        self.detail_rows(card, fields)

        def confirm():
            try:
                self.db.cancel_booking(record_id)
            except ERRORS as exc:
                self.status.set(str(exc))
                return
            self.navigate("Карточка записи", record_id, "Запись отменена, место освобождено.")

        self.actions(box, ("Подтвердить отмену", confirm),
                     ("Назад", lambda: self.navigate("Карточка записи", record_id)),
                     primary="Подтвердить отмену")

    def document_view(self, box, record_id):
        fields, status = self.record_details(record_id)
        if status != STATUSES[1]:
            raise ValueError("Подтверждение доступно после обработки заявки.")
        heading = f"Подтверждение записи №{record_id}"
        fields = (*fields, ("Статус", status))
        ttk.Label(box, text="Предпросмотр документа · PDF", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 12))
        paper = self.surface(box)
        ttk.Label(paper, text=HEADING.upper(), style="CardLabel.TLabel").pack(anchor="w", pady=(8, 14))
        ttk.Label(paper, text=heading, style="DocumentTitle.TLabel").pack(anchor="w", pady=(0, 8))
        self.detail_rows(paper, fields)

        def save():
            filename = filedialog.asksaveasfilename(
                parent=self, title="Сохранение на диск", initialfile=f"подтверждение-{record_id}.pdf",
                defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
            )
            if not filename:
                return
            target = Path(filename)
            if target.suffix.lower() != ".pdf":
                self.status.set("Укажите имя файла с расширением .pdf.")
                return
            try:
                live_fields, live_status = self.record_details(record_id)
                if live_status != status or live_fields != fields[:-1]:
                    raise ValueError("Запись изменилась. Откройте карточку заново.")
                save_confirmation(target, heading, fields, C)
            except ERRORS as exc:
                self.status.set(f"Ошибка сохранения PDF: {exc}")
                return
            self.navigate("Документ сохранён", (record_id, target))

        self.actions(box, ("Сохранить…", save), ("К записи", lambda: self.navigate("Карточка записи", record_id)),
                     primary="Сохранить…")

    def document_saved(self, box, details):
        record_id, filename = details
        card = self.surface(box)
        ttk.Label(card, text="Файл PDF сохранён", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text=str(filename), style="CardLabel.TLabel", wraplength=680).pack(anchor="w", pady=(7, 0))
        self.actions(box, ("К записи", lambda: self.navigate("Карточка записи", record_id)),
                     ("Открыть предпросмотр", lambda: self.navigate("Подтверждение записи", record_id)),
                     primary="К записи")

    def delete(self, record_id):
        if self.role == "Студент" or not messagebox.askyesno(
                "Удалить запись", f"Удалить запись №{record_id} из базы?", parent=self):
            return
        try:
            self.db.delete_booking(record_id)
            self.navigate(self.booking_list(), notice=f"Запись №{record_id} удалена.")
        except ERRORS as exc:
            self.status.set(str(exc))

    def form_view(self, box, argument):
        staff = self.role != "Студент"
        editing = self.current == "Изменить запись"
        if editing and not staff:
            raise ValueError("Изменение доступно сотруднику.")
        record = self.db.booking(argument) if editing else None
        if editing and record is None:
            raise ValueError("Запись не найдена.")
        student, section, day, status = record or ("" if staff else STUDENT, argument, "", STATUSES[0])
        sections = {f"{r[1]} · {r[0]}": r[0] for r in self.db.sections()}
        name_var = tk.StringVar(value=student)
        section_var = tk.StringVar(value=next((key for key, item in sections.items() if item == section), ""))
        date_var = tk.StringVar(value=day)
        state_var = tk.StringVar(value=status)
        ttk.Label(box, text="Поля со звёздочкой обязательны", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 8))
        for label, widget in (
            ("ФИО студента *", ttk.Entry(box, textvariable=name_var, width=40, state="normal" if staff else "readonly")),
            ("Секция *", ttk.Combobox(box, textvariable=section_var, values=list(sections), state="readonly", width=38)),
            ("Дата занятия * · ГГГГ-ММ-ДД", ttk.Entry(box, textvariable=date_var, width=40)),
        ):
            ttk.Label(box, text=label).pack(anchor="w", pady=(10, 4))
            widget.pack(anchor="w")
        if staff:
            ttk.Label(box, text="Статус *").pack(anchor="w", pady=(10, 4))
            ttk.Combobox(box, textvariable=state_var, values=STATUSES, state="readonly", width=38).pack(anchor="w")
        if editing:
            availability = tk.StringVar()
            ttk.Label(box, textvariable=availability, style="Subtitle.TLabel").pack(anchor="w", pady=(8, 0))

            def refresh_availability(*_):
                selection = sections.get(section_var.get())
                try:
                    spots = self.db.availability(selection, date_var.get().strip())
                except ValueError:
                    spots = None
                if spots and spots[0] is not None:
                    capacity, confirmed = spots
                    availability.set(f"Мест: {capacity}  ·  Подтверждено: {confirmed}  ·  Свободно: {capacity - confirmed}")
                else:
                    availability.set("Выберите секцию и корректную дату для расчёта мест.")

            section_var.trace_add("write", refresh_availability)
            date_var.trace_add("write", refresh_availability)
            refresh_availability()
        error = ttk.Label(box, style="Error.TLabel", wraplength=700)

        def save():
            if editing and state_var.get() == STATUSES[2] and status != STATUSES[2]:
                if not messagebox.askyesno("Отмена записи", "Сохранить запись со статусом «Отменена»?", parent=self):
                    return
            try:
                booking_id = self.db.save_booking(name_var.get(), sections.get(section_var.get()),
                                                  date_var.get().strip(), state_var.get(), argument if editing else None)
                notice = "Изменения сохранены." if editing else "Заявка отправлена сотруднику."
                if staff and not editing:
                    notice = "Запись создана."
                self.navigate("Карточка записи", booking_id, notice)
            except ERRORS as exc:
                error.configure(text=str(exc))
                error.pack(anchor="w")

        submit = "Сохранить" if staff else "Отправить заявку"
        self.actions(box, (submit, save),
                     ("Отмена", lambda: self.navigate("Карточка записи" if editing else self.booking_list(), argument)),
                     primary=submit)

    def load_view(self, box, selected_day):
        day = tk.StringVar(value=selected_day or date.today().isoformat())
        ttk.Label(box, text="Сколько мест осталось на выбранную дату",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(box, text="Дата занятия · ГГГГ-ММ-ДД").pack(anchor="w")
        ttk.Entry(box, textvariable=day, width=18).pack(anchor="w", pady=(4, 0))

        def refresh():
            try:
                rows = self.db.load(day.get().strip())
                self.fill(table, rows)
                totals = (sum(r[1] or 0 for r in rows), sum(r[2] for r in rows), sum(r[3] or 0 for r in rows))
                for metric, value in zip(metrics, totals):
                    metric.configure(text=value)
                comparable = [row for row in rows if row[3] is not None]
                if comparable:
                    section, capacity, _, free = min(comparable, key=lambda row: row[3])
                    self.status.set(f"Наименьший остаток — «{section}»: {free} из {capacity} мест.")
                else:
                    self.status.set("Данных о вместимости секций нет.")
            except ERRORS as exc:
                self.fill(table, [])
                for metric in metrics:
                    metric.configure(text="—")
                self.status.set(str(exc))

        self.actions(box, ("Показать загрузку", refresh), primary="Показать загрузку")
        metrics = self.metrics(box, ("Мест всего", "Подтверждено", "Свободно"))
        table = self.tree(box, ("Секция", "Мест", "Подтверждено", "Свободно"))
        refresh()

    def sql_view(self, box, _):
        preset = tk.StringVar(value=next(iter(PRESETS)))
        ttk.Label(box, text="Готовые запросы").pack(anchor="w")
        picker = ttk.Combobox(box, values=tuple(PRESETS), textvariable=preset, state="readonly", width=32)
        picker.pack(anchor="w", pady=(4, 10))
        editor = tk.Text(box, height=5, font=("Menlo", 12), undo=True, background=C["surface"],
                         foreground=C["ink"], insertbackground=C["ink"], padx=10, pady=8,
                         highlightbackground=C["line"], highlightthickness=1)
        editor.pack(fill="x")

        def load():
            editor.delete("1.0", "end")
            editor.insert("1.0", PRESETS[preset.get()])

        def clear():
            editor.delete("1.0", "end")
            self.fill(table, [])
            self.columns(table, ("Результат",))
            self.status.set("")

        def run():
            sql = editor.get("1.0", "end-1c").strip()
            self.fill(table, [])
            try:
                if not sql:
                    raise ValueError("Введите один SQL-запрос.")
                columns, rows = self.db.execute_query(sql)
                self.columns(table, columns or ("Результат",))
                self.fill(table, rows)
                self.status.set(f"Возвращено строк: {len(rows)}" if columns else "Запрос выполнен. Данные обновлены.")
            except ERRORS as exc:
                self.columns(table, ("Результат",))
                self.status.set(f"Ошибка SQL: {exc}")

        picker.bind("<<ComboboxSelected>>", lambda _: load())
        self.actions(box, ("Выполнить", run), ("Очистить", clear), primary="Выполнить")
        table = self.tree(box, ("Результат",))
        load()

    def transfer_view(self, box, _):
        table, fmt, filename = tk.StringVar(value="Секции"), tk.StringVar(value="CSV"), tk.StringVar()
        for label, variable, values in (
            ("Таблица", table, tuple(TABLE_LABELS)), ("Формат", fmt, ("CSV", "JSON")),
        ):
            ttk.Label(box, text=label).pack(anchor="w", pady=(10, 4))
            ttk.Combobox(box, textvariable=variable, values=values, state="readonly", width=26).pack(anchor="w")
        ttk.Label(box, text="Файл").pack(anchor="w", pady=(10, 4))
        ttk.Entry(box, textvariable=filename, width=60, state="readonly").pack(anchor="w")
        ttk.Label(box, text="Импорт добавляет строки. При ошибке изменения отменяются.",
                  style="Subtitle.TLabel").pack(anchor="w", pady=10)

        chosen_operation = None

        def reset(*_):
            nonlocal chosen_operation
            chosen_operation = None
            filename.set("")
            execute.configure(text="Выполнить")
            execute.state(["disabled"])
            self.status.set("")

        def choose_file(importing):
            nonlocal chosen_operation
            suffix = fmt.get().lower()
            options = {"parent": self, "filetypes": [(fmt.get(), f"*.{suffix}")]}
            path = filedialog.askopenfilename(**options) if importing else filedialog.asksaveasfilename(
                **options, defaultextension=f".{suffix}", initialfile=f"{TABLE_LABELS[table.get()]}.{suffix}")
            if not path:
                return
            if Path(path).suffix.lower() != f".{suffix}":
                self.status.set(f"Выберите файл с расширением .{suffix}.")
                return
            filename.set(path)
            chosen_operation = importing
            execute.configure(text="Импортировать" if importing else "Экспортировать",
                              style="Primary.TButton" if importing else "TButton")
            execute.state(["!disabled"])
            self.status.set("Файл выбран.")

        def transfer():
            if chosen_operation is None:
                return
            importing = chosen_operation
            operation = self.db.import_data if importing else self.db.export_data
            try:
                count = operation(TABLE_LABELS[table.get()], filename.get(), fmt.get().lower())
                execute.state(["disabled"])
                self.status.set(f"{'Импортировано' if importing else 'Экспортировано'} строк: {count}.")
            except ERRORS as exc:
                self.status.set(f"Ошибка {'импорта' if importing else 'экспорта'}: {exc}")

        self.actions(box, ("Выбрать для импорта…", lambda: choose_file(True)),
                     ("Выбрать для экспорта…", lambda: choose_file(False)),
                     primary="Выбрать для импорта…")
        execute = self.button(box, "Выполнить", transfer, True)
        execute.pack(anchor="w")
        execute.state(["disabled"])
        table.trace_add("write", reset)
        fmt.trace_add("write", reset)


if __name__ == "__main__":
    App().mainloop()

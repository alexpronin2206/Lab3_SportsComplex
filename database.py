"""SQLite storage and validation for the sports complex."""
import csv
from datetime import date
import json
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sports_complex.db")
STATUSES = ("На рассмотрении", "Подтверждена", "Отменена")
TABLES = {
    "sections": ("id", "name", "coach", "max_capacity"),
    "bookings": ("id", "student_name", "section_id", "booking_date", "status"),
}
BOOKINGS = """
    SELECT b.id, b.student_name, s.name, b.booking_date, b.status
    FROM bookings b LEFT JOIN sections s ON b.section_id = s.id
"""
LOAD = """
    SELECT s.name AS 'Секция', s.max_capacity AS 'Мест',
           COUNT(b.id) AS 'Подтверждено',
           s.max_capacity - COUNT(b.id) AS 'Свободно'
    FROM sections s LEFT JOIN bookings b
      ON b.section_id = s.id AND b.status = 'Подтверждена' AND b.booking_date = ?
    GROUP BY s.id ORDER BY s.name
"""
PRESETS = {
    "Все секции": "SELECT * FROM sections ORDER BY name;",
    "Записи студентов": BOOKINGS.strip() + " ORDER BY b.booking_date DESC, b.id DESC;",
    "Секции с вместимостью > 12": "SELECT * FROM sections WHERE max_capacity > 12;",
}


class SportsComplexDB:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self.conn = None

    def connect(self):
        if self.conn is not None:
            return
        conn = sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                for table, required in TABLES.items():
                    columns = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
                    if not (set(required) - {"status"}).issubset(columns):
                        raise ValueError(f"В выбранной базе отсутствует ожидаемая таблица {table}.")
                    if table == "bookings" and "status" not in columns:
                        conn.execute("ALTER TABLE bookings ADD COLUMN status TEXT NOT NULL "
                                     "DEFAULT 'Подтверждена'")
                self._create_history(conn)
        except BaseException:
            conn.close()
            raise
        self.conn = conn

    @staticmethod
    def _create_history(conn):
        conn.execute("""
            CREATE TABLE IF NOT EXISTS booking_status_history (
                id INTEGER PRIMARY KEY,
                booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
                status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS booking_history_order
            ON booking_status_history (booking_id, id)
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS booking_history_insert
            AFTER INSERT ON bookings
            BEGIN
                INSERT INTO booking_status_history (booking_id, status)
                VALUES (NEW.id, NEW.status);
            END
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS booking_history_update
            AFTER UPDATE OF status ON bookings WHEN OLD.status IS NOT NEW.status
            BEGIN
                INSERT INTO booking_status_history (booking_id, status)
                SELECT NEW.id, OLD.status
                WHERE NOT EXISTS (
                    SELECT 1 FROM booking_status_history WHERE booking_id = NEW.id
                );
                INSERT INTO booking_status_history (booking_id, status)
                VALUES (NEW.id, NEW.status);
            END
        """)

    def history(self, booking_id):
        return [row[0] for row in self.conn.execute(
            "SELECT status FROM booking_status_history WHERE booking_id = ? ORDER BY id", (booking_id,)
        )]

    def cancel_booking(self, booking_id):
        with self.conn:
            result = self.conn.execute(
                "UPDATE bookings SET status = ? WHERE id = ? AND status = ?",
                (STATUSES[2], booking_id, STATUSES[1]),
            )
            if result.rowcount != 1:
                raise ValueError("Можно отменить только подтверждённую запись.")

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def execute_query(self, query):
        try:
            cursor = self.conn.execute(query)
            columns = tuple(d[0] for d in cursor.description or ())
            rows = cursor.fetchall()
            self.conn.commit()
            return columns, rows
        except sqlite3.Error:
            self.conn.rollback()
            raise

    def sections(self):
        return self.conn.execute("SELECT id, name, coach, max_capacity FROM sections ORDER BY id").fetchall()

    def bookings(self, student=None):
        where = " WHERE b.student_name = ?" if student else ""
        return self.conn.execute(
            BOOKINGS + where + " ORDER BY b.booking_date DESC, b.id DESC",
            (student,) if student else (),
        ).fetchall()

    def booking(self, booking_id):
        return self.conn.execute(
            "SELECT student_name, section_id, booking_date, status FROM bookings WHERE id = ?",
            (booking_id,),
        ).fetchone()

    @staticmethod
    def validate_date(value):
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() == value:
                return
        except (ValueError, TypeError):
            pass
        raise ValueError("Введите существующую дату в формате ГГГГ-ММ-ДД.")

    def _check_booking(self, student, section, day, status, booking_id=None):
        if not isinstance(student, str) or not student.strip():
            raise ValueError("Введите ФИО студента.")
        self.validate_date(day)
        if status not in STATUSES:
            raise ValueError("Выберите допустимый статус.")
        current_section = self.conn.execute("SELECT max_capacity FROM sections WHERE id = ?", (section,)).fetchone()
        if current_section is None:
            raise ValueError("Выберите существующую секцию.")
        if status == "Отменена":
            return
        args = (section, day, booking_id)
        where = "section_id = ? AND booking_date = ? AND id IS NOT ?"
        if self.conn.execute(
            f"SELECT 1 FROM bookings WHERE {where} AND student_name = ? AND status <> 'Отменена'",
            (*args, student.strip()),
        ).fetchone():
            raise ValueError("У студента уже есть активная запись в эту секцию на выбранную дату.")
        if status == "Подтверждена":
            occupied = self.conn.execute(
                f"SELECT COUNT(*) FROM bookings WHERE {where} AND status = 'Подтверждена'", args
            ).fetchone()[0]
            if occupied >= current_section[0]:
                raise ValueError("На эту дату мест нет. Выберите другую дату или секцию.")

    def save_booking(self, student, section, day, status=STATUSES[0], booking_id=None):
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            self._check_booking(student, section, day, status, booking_id)
            values = student.strip(), section, day, status
            if booking_id is None:
                return self.conn.execute(
                    "INSERT INTO bookings(student_name, section_id, booking_date, status) VALUES (?, ?, ?, ?)",
                    values,
                ).lastrowid
            result = self.conn.execute(
                "UPDATE bookings SET student_name=?, section_id=?, booking_date=?, status=? WHERE id=?",
                (*values, booking_id),
            )
            if result.rowcount != 1:
                raise ValueError("Запись не найдена. Обновите список.")
            return booking_id

    def delete_booking(self, booking_id):
        with self.conn:
            self.conn.execute("DELETE FROM bookings WHERE id=?", (booking_id,))

    def availability(self, section_id, day):
        self.validate_date(day)
        return self.conn.execute("""
            SELECT s.max_capacity, COUNT(b.id)
            FROM sections s LEFT JOIN bookings b
              ON b.section_id = s.id AND b.status = ? AND b.booking_date = ?
            WHERE s.id = ? GROUP BY s.id
        """, (STATUSES[1], day, section_id)).fetchone()

    def load(self, day):
        self.validate_date(day)
        return self.conn.execute(LOAD, (day,)).fetchall()

    def import_data(self, table, filename, fmt):
        allowed = TABLES[table]
        required = set(allowed) - ({"id", "status"} if table == "bookings" else {"id"})
        with open(filename, encoding="utf-8-sig", newline="") as stream:
            if fmt == "csv":
                reader = csv.DictReader(stream, strict=True)
                header = reader.fieldnames or []
                if len(set(header)) != len(header) or not required <= set(header) <= set(allowed):
                    raise ValueError("Заголовок CSV не соответствует выбранной таблице.")
                rows = list(reader)
            elif fmt == "json":
                rows = json.load(stream)
                if not isinstance(rows, list):
                    raise ValueError("JSON должен содержать массив объектов.")
            else:
                raise ValueError("Выберите CSV или JSON.")
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            for number, row in enumerate(rows, 1):
                try:
                    if not isinstance(row, dict) or not required <= set(row) <= set(allowed):
                        raise ValueError("Проверьте имена полей и число колонок.")
                    if any(row[k] is None for k in row if k != "coach"):
                        raise ValueError("Заполните обязательные поля.")
                    row = dict(row)
                    for key in ("id", "section_id", "max_capacity"):
                        if key in row:
                            if type(row[key]) not in (int, str) or int(row[key]) < 1:
                                raise ValueError(f"Поле {key} должно быть целым положительным числом.")
                            row[key] = int(row[key])
                    if table == "bookings":
                        row.setdefault("status", "Подтверждена")
                        self._check_booking(row["student_name"], row["section_id"],
                                            row["booking_date"], row["status"])
                        row["student_name"] = row["student_name"].strip()
                    else:
                        if not isinstance(row["name"], str) or not row["name"].strip():
                            raise ValueError("Укажите название секции.")
                        if row["coach"] is not None and not isinstance(row["coach"], str):
                            raise ValueError("Имя тренера должно быть текстом.")
                        row["name"] = row["name"].strip()
                    columns = [key for key in allowed if key in row]
                    self.conn.execute(
                        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                        tuple(row[key] for key in columns),
                    )
                except (ValueError, sqlite3.Error) as exc:
                    raise ValueError(f"Запись {number}: {exc}") from exc
        return len(rows)

    def export_data(self, table, filename, fmt):
        columns = TABLES[table]
        if fmt not in ("csv", "json"):
            raise ValueError("Выберите CSV или JSON.")
        rows = self.conn.execute(f"SELECT {', '.join(columns)} FROM {table} ORDER BY id").fetchall()
        with open(filename, "w", encoding="utf-8-sig" if fmt == "csv" else "utf-8", newline="") as stream:
            if fmt == "csv":
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(rows)
            else:
                json.dump([dict(zip(columns, row)) for row in rows], stream, ensure_ascii=False, indent=2)
        return len(rows)

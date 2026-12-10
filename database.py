import sqlite3
import csv
import json

class SportsComplexDB:
    def __init__(self, db_name="sports_complex.db"):
        self.db_name = db_name
        self.conn = None
        self.cursor = None

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.cursor = self.conn.cursor()
            self._create_tables()
            return True, None
        except sqlite3.Error as e:
            return False, str(e)

    def _create_tables(self):
        # Таблица секций (пункт 8 методички - предметная область)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                coach TEXT,
                max_capacity INTEGER
            )
        ''')
        # Таблица записей студентов
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                section_id INTEGER,
                booking_date TEXT,
                FOREIGN KEY(section_id) REFERENCES sections(id)
            )
        ''')
        self.conn.commit()

        # Заполнение тестовыми данными, если таблица пуста
        count = self.cursor.execute("SELECT count(*) FROM sections").fetchone()[0]
        if count == 0:
            self.cursor.executemany(
                "INSERT INTO sections (name, coach, max_capacity) VALUES (?, ?, ?)",
                [
                    ("Плавание", "Иванов И.И.", 20),
                    ("Тренажерный зал", "Петров П.П.", 15),
                    ("Дзюдо", "Сидоров С.С.", 10),
                    ("Бокс", "Кличко В.В.", 12),
                ],
            )
            self.conn.commit()

    # Пункт 3.1: Выполнение произвольных SQL-запросов
    def execute_query(self, query):
        try:
            self.cursor.execute(query)
            if query.strip().upper().startswith("SELECT"):
                columns = [d[0] for d in self.cursor.description]
                rows = self.cursor.fetchall()
                return True, columns, rows
            else:
                self.conn.commit()
                return True, None, None
        except sqlite3.Error as e:
            # Пункт 3.2: Обработка ошибок
            return False, f"Ошибка SQL: {e}", None

    def get_all_sections(self):
        self.cursor.execute("SELECT * FROM sections")
        return self.cursor.fetchall()

    def get_all_bookings(self):
        self.cursor.execute('''
            SELECT b.id, b.student_name, s.name, b.booking_date
            FROM bookings b
            JOIN sections s ON b.section_id = s.id
        ''')
        return self.cursor.fetchall()

    def add_booking(self, student_name, section_id, booking_date):
        self.cursor.execute(
            "INSERT INTO bookings (student_name, section_id, booking_date) VALUES (?, ?, ?)",
            (student_name, section_id, booking_date)
        )
        self.conn.commit()

    # Пункт 6.1: Экспорт в CSV/JSON
    def export_data(self, table_name, filename, fmt):
        self.cursor.execute(f"SELECT * FROM {table_name}")
        rows = self.cursor.fetchall()
        columns = [d[0] for d in self.cursor.description]
        
        with open(filename, 'w', encoding='utf-8') as f:
            if fmt == 'csv':
                writer = csv.writer(f)
                writer.writerow(columns)
                writer.writerows(rows)
            else: # json
                data = [dict(zip(columns, row)) for row in rows]
                json.dump(data, f, ensure_ascii=False, indent=2)
        return len(rows)

    # Пункт 6.2: Импорт из CSV/JSON
    def import_data(self, table_name, filename, fmt):
        with open(filename, 'r', encoding='utf-8') as f:
            if fmt == 'csv':
                reader = csv.reader(f)
                headers = next(reader) # пропускаем заголовок
                for row in reader:
                    placeholders = ','.join(['?'] * len(row))
                    self.cursor.execute(f"INSERT INTO {table_name} VALUES ({placeholders})", row)
            else: # json
                data = json.load(f)
                if data:
                    columns = list(data[0].keys())
                    placeholders = ','.join(['?'] * len(columns))
                    col_names = ','.join(columns)
                    for item in data:
                        values = [item[col] for col in columns]
                        self.cursor.execute(f"INSERT INTO {table_name} ({col_names}) VALUES ({placeholders})", values)
        self.conn.commit()
        return True

    # Пункт 2.3: Закрытие соединения
    def close(self):
        if self.conn:
            self.conn.close()

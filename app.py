import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import SportsComplexDB

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ИСС Спорткомплекс МГТУ")
        self.geometry("1100x750")
        
        # Пункт 7: Интеграция дизайна (цвета МГТУ)
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except:
            pass
        self.style.configure("TButton", font=("Arial", 10))
        self.style.configure("Header.TLabel", font=("Arial", 16, "bold"), foreground="#00529B")
        
        # Пункт 2.1: Подключение к БД
        self.db = SportsComplexDB()
        ok, err = self.db.connect()
        if not ok:
            messagebox.showerror("Error", err)
            self.destroy()
            return
        
        # Глобальные горячие клавиши macOS (Cmd+C/V)
        self.bind_all("<Command-a>", self._select_all)
        self.bind_all("<Command-c>", self._copy)
        self.bind_all("<Command-v>", self._paste)
        self.bind_all("<Command-x>", self._cut)
        
        # Пункт 1.2: Меню приложения
        self._menu()
        # Пункт 1.3: Навигация (вкладки)
        self._ui()
        self._load_sec()

    def _select_all(self, event):
        w = event.widget
        if isinstance(w, tk.Text):
            w.tag_add(tk.SEL, "1.0", tk.END)
            return "break"
        elif isinstance(w, tk.Entry):
            w.selection_range(0, tk.END)
            return "break"

    def _copy(self, event):
        w = event.widget
        try:
            if isinstance(w, tk.Text): t = w.get(tk.SEL_FIRST, tk.SEL_LAST)
            elif isinstance(w, tk.Entry): t = w.selection_get()
            else: return
            self.clipboard_clear()
            self.clipboard_append(t)
        except tk.TclError: pass
        return "break"

    def _paste(self, event):
        w = event.widget
        try:
            t = self.selection_get(selection=tk.CLIPBOARD)
            if isinstance(w, tk.Text): w.insert(tk.INSERT, t)
            elif isinstance(w, tk.Entry): w.insert(tk.INSERT, t)
        except tk.TclError: pass
        return "break"

    def _cut(self, event):
        w = event.widget
        try:
            if isinstance(w, tk.Text):
                t = w.get(tk.SEL_FIRST, tk.SEL_LAST)
                w.delete(tk.SEL_FIRST, tk.SEL_LAST)
            elif isinstance(w, tk.Entry):
                t = w.selection_get()
                w.delete(tk.SEL_FIRST, tk.SEL_LAST)
            else: return
            self.clipboard_clear()
            self.clipboard_append(t)
        except tk.TclError: pass
        return "break"

    def _menu(self):
        mb = tk.Menu(self)
        self.config(menu=mb)
        
        fm = tk.Menu(mb, tearoff=0)
        mb.add_cascade(label="Файл", menu=fm)
        fm.add_command(label="Экспорт секций CSV", command=lambda: self._exp("sections", "csv"))
        fm.add_command(label="Экспорт записей JSON", command=lambda: self._exp("bookings", "json"))
        fm.add_command(label="Импорт секций CSV", command=lambda: self._imp("sections", "csv"))
        fm.add_separator()
        fm.add_command(label="Выход", command=self._quit)
        
        qm = tk.Menu(mb, tearoff=0)
        mb.add_cascade(label="Запросы", menu=qm)
        # Пункт 5.1: Предопределенные запросы
        qm.add_command(label="Все секции", command=lambda: self._pre("SELECT * FROM sections"))
        qm.add_command(label="Записи студентов", command=lambda: self._pre("SELECT b.id, b.student_name, s.name, b.booking_date FROM bookings b JOIN sections s ON b.section_id = s.id"))
        qm.add_command(label="Секции с вместимостью > 12", command=lambda: self._pre("SELECT * FROM sections WHERE max_capacity > 12"))
        
        hm = tk.Menu(mb, tearoff=0)
        mb.add_cascade(label="Справка", menu=hm)
        hm.add_command(label="О программе", command=lambda: messagebox.showinfo("О программе", "ИСС Спорткомплекс МГТУ\nЛабораторная работа №3 (Часть 2)\nИУ-5 МГТУ им. Н.Э. Баумана"))

    def _ui(self):
        ttk.Label(self, text="Спорткомплекс МГТУ", style="Header.TLabel").pack(pady=10)
        
        nb = ttk.Notebook(self)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Вкладка 1: Секции (Пункт 4)
        t1 = ttk.Frame(nb)
        nb.add(t1, text="Секции")
        self._build_sections_tab(t1)
        
        # Вкладка 2: SQL-консоль (Пункт 3)
        t2 = ttk.Frame(nb)
        nb.add(t2, text="SQL-консоль")
        self._build_sql_tab(t2)
        
        # Вкладка 3: Запись на секцию (Пункт 8 - Предметная область)
        t3 = ttk.Frame(nb)
        nb.add(t3, text="Запись на секцию")
        self._build_booking_tab(t3)

    def _build_sections_tab(self, parent):
        # Пункт 4.2: Treeview
        cols = ("id", "n", "c", "m")
        self.tr_sec = ttk.Treeview(parent, columns=cols, show="headings")
        for i, h, w in [("id", "ID", 50), ("n", "Название", 250), ("c", "Тренер", 250), ("m", "Мест", 100)]:
            self.tr_sec.heading(i, text=h)
            self.tr_sec.column(i, width=w)
        self.tr_sec.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(btn_frame, text="Обновить", command=self._load_sec).pack(side=tk.LEFT, padx=5)

    def _build_sql_tab(self, parent):
        ttk.Label(parent, text="Введите SQL-запрос:", font=("Arial", 11, "bold")).pack(anchor=tk.W, padx=10, pady=5)
        
        self.sql_txt = tk.Text(parent, height=5, font=("Consolas", 12), undo=True)
        self.sql_txt.pack(fill=tk.X, padx=10, pady=5)
        self.sql_txt.insert("1.0", "SELECT * FROM sections;")
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(btn_frame, text="▶ Выполнить", command=self._run).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Очистить", command=lambda: self.sql_txt.delete("1.0", tk.END)).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(parent, text="Результат:", font=("Arial", 11, "bold")).pack(anchor=tk.W, padx=10, pady=5)
        
        self.res_txt = tk.Text(parent, height=12, state=tk.DISABLED, bg="#F0F0F0", font=("Consolas", 11))
        self.res_txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    def _build_booking_tab(self, parent):
        frame = ttk.Frame(parent, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Запись студента на секцию", font=("Arial", 14, "bold")).pack(anchor=tk.W, pady=10)
        
        ttk.Label(frame, text="ФИО студента:").pack(anchor=tk.W, pady=5)
        self.e_name = ttk.Entry(frame, width=50)
        self.e_name.pack(anchor=tk.W, pady=5)
        
        ttk.Label(frame, text="Выберите секцию:").pack(anchor=tk.W, pady=5)
        self.cb_sec = ttk.Combobox(frame, state="readonly", width=47)
        self.cb_sec.pack(anchor=tk.W, pady=5)
        
        ttk.Label(frame, text="Дата (ГГГГ-ММ-ДД):").pack(anchor=tk.W, pady=5)
        self.e_date = ttk.Entry(frame, width=50)
        self.e_date.pack(anchor=tk.W, pady=5)
        self.e_date.insert(0, "2026-12-10")
        
        ttk.Button(frame, text="Записать на секцию", command=self._book).pack(pady=20)
        
        self._upd_cb()

    def _load_sec(self):
        for i in self.tr_sec.get_children():
            self.tr_sec.delete(i)
        for r in self.db.get_all_sections():
            self.tr_sec.insert("", tk.END, values=r)

    def _upd_cb(self):
        secs = self.db.get_all_sections()
        self.s_map = {f"{s[1]} (ID:{s[0]})": s[0] for s in secs}
        self.cb_sec['values'] = list(self.s_map.keys())
        if self.s_map:
            self.cb_sec.current(0)

    def _book(self):
        n, d, sl = self.e_name.get(), self.e_date.get(), self.cb_sec.get()
        if not n or not sl:
            messagebox.showwarning("Ошибка", "Заполните все поля")
            return
        try:
            self.db.add_booking(n, self.s_map[sl], d)
            messagebox.showinfo("Успех", f"Студент {n} записан!")
            self.e_name.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _run(self):
        q = self.sql_txt.get("1.0", tk.END).strip()
        if not q:
            self._show_result("Введите SQL-запрос", error=True)
            return
        # Пункт 3.1 и 3.2
        ok, c, r = self.db.execute_query(q)
        self.res_txt.config(state=tk.NORMAL)
        self.res_txt.delete("1.0", tk.END)
        if not ok:
            self.res_txt.insert("1.0", c)
            self.res_txt.tag_config("err", foreground="red")
            self.res_txt.tag_add("err", "1.0", tk.END)
        elif r is not None:
            h = " | ".join(c)
            lines = [h, "-" * len(h)] + [" | ".join(str(x) for x in row) for row in r]
            lines.append(f"\nВозвращено строк: {len(r)}")
            self.res_txt.insert("1.0", "\n".join(lines))
        else:
            self.res_txt.insert("1.0", "Выполнено успешно.")
        self.res_txt.config(state=tk.DISABLED)

    def _pre(self, q):
        self.sql_txt.delete("1.0", tk.END)
        self.sql_txt.insert("1.0", q)
        self._run()

    def _show_result(self, text, error=False):
        self.res_txt.config(state=tk.NORMAL)
        self.res_txt.delete("1.0", tk.END)
        self.res_txt.insert("1.0", text)
        if error:
            self.res_txt.tag_config("err", foreground="red")
            self.res_txt.tag_add("err", "1.0", tk.END)
        self.res_txt.config(state=tk.DISABLED)

    def _exp(self, t, f):
        fn = filedialog.asksaveasfilename(defaultextension=f".{f}", filetypes=[(f.upper(), f"*.{f}")])
        if fn:
            try:
                cnt = self.db.export_data(t, fn, f)
                messagebox.showinfo("OK", f"Экспортировано {cnt} строк")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _imp(self, t, f):
        fn = filedialog.askopenfilename(filetypes=[(f.upper(), f"*.{f}")])
        if fn:
            try:
                self.db.import_data(t, fn, f)
                self._load_sec()
                self._upd_cb()
                messagebox.showinfo("OK", "Импортировано")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _quit(self):
        self.db.close()
        self.destroy()

if __name__ == "__main__":
    App().mainloop()

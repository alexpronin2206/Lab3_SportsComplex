import tkinter as tk

root = tk.Tk()
root.title("Тест Tkinter")
root.geometry("400x300")

label = tk.Label(root, text="Если видишь это окно — Tkinter работает!", font=("Arial", 16))
label.pack(pady=50)

button = tk.Button(root, text="Закрыть", command=root.destroy, font=("Arial", 12))
button.pack()

print("Окно создано, запускаем mainloop...")
root.mainloop()
print("Окно закрыто")

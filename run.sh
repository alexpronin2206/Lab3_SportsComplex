#!/bin/sh
set -eu
cd "$(dirname "$0")"
app_runtime="${HOME}/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
for interpreter in "${PYTHON:-python3}" /usr/bin/python3 "$app_runtime"; do
    if "$interpreter" -c 'import tkinter, reportlab' >/dev/null 2>&1; then
        exec "$interpreter" app.py
    fi
done
printf '%s\n' 'Нужен Python 3 с Tkinter и ReportLab. Установите зависимости: python3 -m pip install -r requirements.txt.' >&2
exit 1

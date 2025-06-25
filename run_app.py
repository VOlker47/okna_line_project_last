import subprocess
import webview
import os
import sys

PROJECT_PATH = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
MANAGE_PATH = os.path.join(PROJECT_PATH, 'manage.py')

print("PROJECT_PATH:", PROJECT_PATH)
print("MANAGE_PATH:", MANAGE_PATH)
if not os.path.exists(MANAGE_PATH):
    print("Не найден manage.py по пути:", MANAGE_PATH)
    input("Нажмите Enter для выхода")
    exit(1)

subprocess.Popen(['python', MANAGE_PATH, 'runserver'], cwd=PROJECT_PATH)
webview.create_window("Окна Лайн", "http://localhost:8000/")
webview.start()

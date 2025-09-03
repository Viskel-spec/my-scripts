import sys
import os
import winreg  # из пакета стандартной библиотеки

def add_to_registry_for_autorun(name, script_path, pythonw_path=None):
    """
    Добавляет запись в реестр для автозапуска Python-скрипта.
    
    name        – имя ключа в реестре (как будет называться в "Run")
    script_path – полный путь к вашему .py файлу
    pythonw_path – путь к pythonw.exe. Если None, попробуем вывести из sys.executable
    """
    if pythonw_path is None:
        # Попробуем автоматически получить путь к pythonw.exe
        # sys.executable обычно указывает на python.exe, меняем на pythonw.exe
        python_exe = sys.executable
        pythonw_path = (python_exe.replace("python.exe", "pythonw.exe") 
                        if "python.exe" in python_exe.lower() 
                        else python_exe)

    # Убедимся, что пути обёрнуты в кавычки, если в них есть пробелы
    pythonw_path = f'"{pythonw_path}"'
    script_path = f'"{script_path}"'
    
    # Команда, которая будет запускаться
    command = f"{pythonw_path} {script_path}"

    # Путь к ветке реестра
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"

    # Открываем ключ реестра для текущего пользователя
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
        # Создаём/обновляем строковое значение (REG_SZ) с именем "name"
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)
    print(f"[OK] Автозапуск добавлен в реестр под именем '{name}': {command}")


if __name__ == "__main__":
    # Пример использования
    # Полный путь к вашему скрипту
    script_full_path = os.path.abspath("zip_hotkey.py")  # или другой путь
    
    # Как будет называться запись в реестре
    registry_name = "MyPythonZipHotkey"

    add_to_registry_for_autorun(registry_name, script_full_path)

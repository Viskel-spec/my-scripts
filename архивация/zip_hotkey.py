import os
import zipfile
import ctypes
import keyboard
import win32com.client
import pythoncom
from datetime import datetime


def get_selected_files_in_explorer():
    pythoncom.CoInitialize()
    shell = win32com.client.Dispatch("Shell.Application")
    foreground_hwnd = ctypes.windll.user32.GetForegroundWindow()

    for window in shell.Windows():
        if window.HWND == foreground_hwnd:
            folder = window.Document
            items = folder.SelectedItems()
            selected_paths = [item.Path for item in items]
            pythoncom.CoUninitialize()
            return selected_paths

    pythoncom.CoUninitialize()
    return []


def add_path_to_zip(zip_file_obj, path, base_folder):
    """
    Добавляет в zip либо конкретный файл, либо всё содержимое папки (рекурсивно).
    base_folder нужен, чтобы корректно сформировать arcname (относительный путь внутри архива).
    """
    if os.path.isfile(path):
        # Если это файл, просто добавляем
        relative_path = os.path.relpath(path, base_folder)
        zip_file_obj.write(path, arcname=relative_path)
    else:
        # Если это папка, рекурсивно обходим все файлы внутри
        for root, dirs, files in os.walk(path):
            for filename in files:
                full_path = os.path.join(root, filename)
                # Получаем относительный путь относительно base_folder,
                # чтобы в архиве сохранялась иерархия
                relative_path = os.path.relpath(full_path, base_folder)
                zip_file_obj.write(full_path, arcname=relative_path)


def zip_selected_files():
    files = get_selected_files_in_explorer()
    if not files:
        print(
            "Не удалось обнаружить выделенные файлы или нет активного окна Проводника."
        )
        return

    # Предположим, что все выделенные объекты лежат в одной папке
    parent_folder = os.path.dirname(files[0])

    # Новая логика: если в пути есть слово "flip", добавляем к имени архива родительскую папку
    if "flip" in parent_folder.lower():
        # если выбран ровно один элемент и это папка
        if len(files) == 1 and os.path.isdir(files[0]):
            folder_name = os.path.basename(files[0])
            parent_name = os.path.basename(os.path.dirname(files[0]))
        else:
            folder_name = os.path.basename(parent_folder)
            parent_name = os.path.basename(os.path.dirname(parent_folder))
        zip_filename = (
            f"{folder_name} {parent_name} "
            f"{datetime.now().strftime('%d.%m.%y  %H-%M')}.zip"
        )
    else:
        folder_name = os.path.basename(parent_folder)
        zip_filename = f"{folder_name}.zip"

    zip_path = os.path.join(parent_folder, zip_filename)

    # Создаем (или перезаписываем) zip-архив
    with zipfile.ZipFile(
        zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, strict_timestamps=False
    ) as zf:
        for item in files:
            add_path_to_zip(zf, item, parent_folder)
    print(f"Создан архив: {zip_path}")


def main():
    keyboard.add_hotkey("ctrl+alt+z", zip_selected_files)
    print(
        "Скрипт запущен. Нажмите Ctrl+Alt+Z, чтобы заархивировать выделенные файлы.\n"
    )
    print("Нажмите Ctrl+C, чтобы выйти из скрипта.")
    keyboard.wait()


if __name__ == "__main__":
    main()

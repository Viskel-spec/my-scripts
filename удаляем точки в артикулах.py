import os


def rename_files_and_dirs(folder_path):
    # 1) Переименование файлов
    for root, dirs, files in os.walk(folder_path):
        for filename in files:
            base, ext = os.path.splitext(filename)
            new_base = base.replace(".", "_")
            new_name = new_base + ext
            if new_name != filename:
                src = os.path.join(root, filename)
                dst = os.path.join(root, new_name)
                try:
                    os.rename(src, dst)
                    print(f"Файл: {src} → {dst}")
                except Exception as e:
                    print(f"Ошибка при переименовании файла {src}: {e}")

    # 2) Переименование папок (снизу вверх)
    for root, dirs, files in os.walk(folder_path, topdown=False):
        for dir_name in dirs:
            if "." in dir_name:
                new_dir = dir_name.replace(".", "_")
                src = os.path.join(root, dir_name)
                dst = os.path.join(root, new_dir)
                try:
                    os.rename(src, dst)
                    print(f"Папка: {src} → {dst}")
                except Exception as e:
                    print(f"Ошибка при переименовании папки {src}: {e}")


if __name__ == "__main__":
    folder = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2025\06\09\img\09.06.2025"
    rename_files_and_dirs(folder)

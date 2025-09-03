import os
from wand.image import Image

# Функция для конвертации HEIC в JPG с использованием ImageMagick и Wand
def convert_heic_to_jpg(heic_file_path, jpg_file_path):
    try:
        with Image(filename=heic_file_path) as img:
            img.format = 'jpeg'
            img.save(filename=jpg_file_path)
            print(f"Конвертация завершена: {heic_file_path} -> {jpg_file_path}")

    except Exception as e:
        print(f"Ошибка при конвертации {heic_file_path}: {e}")

# Путь к директории, где лежат файлы HEIC
directory = r'C:\Users\DIAS.MURATOV\Desktop\тестовый тест теста'

# Поиск всех файлов формата HEIC и их конвертация в JPG
for root, dirs, files in os.walk(directory):
    for file in files:
        if file.lower().endswith(".heic"):
            heic_file_path = os.path.join(root, file)
            jpg_file_path = os.path.join(root, f"{os.path.splitext(file)[0]}.jpg")

            # Конвертация HEIC в JPG
            convert_heic_to_jpg(heic_file_path, jpg_file_path)

import os

# Путь к папке, где нужно удалить файлы AAE
directory = r'C:\Users\DIAS.MURATOV\Desktop\ф'  # Укажите путь к вашей папке

# Удаляем все файлы с расширением .aae
for filename in os.listdir(directory):
    if filename.lower().endswith('.aae'):
        file_path = os.path.join(directory, filename)
        try:
            os.remove(file_path)
            print(f"Файл {filename} был удален")
        except Exception as e:
            print(f"Не удалось удалить файл {filename}. Ошибка: {e}")

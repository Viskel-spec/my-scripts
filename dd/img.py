import os
import shutil
from openpyxl import load_workbook

# Пути
source_img_path = "C:/Users/yessen.biakhmet/Desktop/Тестируем/img"
xlsm_file_path = "C:/Users/yessen.biakhmet/Desktop/Тестируем/кеды"
target_path = "C:/Users/yessen.biakhmet/Desktop/Тестируем/кеды"

# Находим файл *.xlsm
for root, dirs, files in os.walk(xlsm_file_path):
    for file in files:
        if file.endswith(".xlsm"):
            xlsm_file_path = os.path.join(root, file)
            break

# Открываем файл *.xlsm и читаем артикулы из столбца D, начиная с 4 строки
wb = load_workbook(filename=xlsm_file_path, read_only=True)
ws = wb.active
skus = [str(ws[f'D{i}'].value).strip() for i in range(4, ws.max_row + 1) if ws[f'D{i}'].value]

# Ищем директории с фото по артикулам и копируем их
print("Найденные артикулы:", skus)

for sku in skus:
    sku_path = os.path.join(source_img_path, sku)
    print(f"Проверка пути: {sku_path}")
    if os.path.exists(sku_path):
        print(f"Директория найдена, копирование: {sku_path}")
        shutil.copytree(sku_path, os.path.join(target_path, os.path.basename(sku_path)), dirs_exist_ok=True)
    else:
        print(f"Директория не найдена: {sku_path}")

print("Копирование завершено.")

from openpyxl import load_workbook
import os

def копировать_данные(путь_к_папке, имя_файла1):
    # Загрузка основного файла
    путь_к_файлу1 = os.path.join(путь_к_папке, имя_файла1)
    wb1 = load_workbook(путь_к_файлу1, keep_vba=True)
    ws1 = wb1.active
    
    # Поиск и открытие второго файла
    for файл in os.listdir(путь_к_папке):
        if файл.endswith(".xlsm") and файл != имя_файла1:
            путь_к_файлу2 = os.path.join(путь_к_папке, файл)
            wb2 = load_workbook(путь_к_файлу2, keep_vba=True)
            
            # Проверка существования листа 'attributes' или его создание
            if "attributes" not in wb2.sheetnames:
                ws2 = wb2.create_sheet("attributes")
            else:
                ws2 = wb2["attributes"]
            
            # Копирование данных из исходной таблицы в лист 'attributes', начиная с 4-й строки
            for row in range(2, ws1.max_row + 1):
                target_row = row + 2  # Смещение для начала с 4-й строки в целевом файле
                ws2.cell(row=target_row, column=1).value = ws1.cell(row=row, column=2).value  # С B в A
                ws2.cell(row=target_row, column=2).value = ws1.cell(row=row, column=3).value  # С C в B
                ws2.cell(row=target_row, column=3).value = ws1.cell(row=row, column=4).value  # С D в C
                ws2.cell(row=target_row, column=4).value = ws1.cell(row=row, column=5).value  # С E в D
                ws2.cell(row=target_row, column=12).value = ws1.cell(row=row, column=8).value # С H в L
                ws2.cell(row=target_row, column=18).value = ws1.cell(row=row, column=9).value # С I в R
                ws2.cell(row=target_row, column=30).value = ws1.cell(row=row, column=7).value # С G в AD
                ws2.cell(row=target_row, column=31).value = ws1.cell(row=row, column=7).value # С G в AE
                ws2.cell(row=target_row, column=26).value = ws1.cell(row=row, column=1).value # С A2 в Z4
                ws2.cell(row=target_row, column=11).value = ws1.cell(row=row, column=6).value # С F2 в K4
            
            # Сохранение изменений во втором файле
            wb2.save(путь_к_файлу2)
            print("Данные успешно скопированы в лист 'attributes', начиная с 4-й строки.")
            break  # Выход из цикла после обработки файла
    else:
        print("Второй файл не найден.")

    # Закрытие файлов
    wb1.close()
    if wb2:
        wb2.close()

# Пример использования
путь_к_папке = "C:/Users/yessen.biakhmet/Desktop/dd"
имя_файла1 = "таблица1.xlsm"
копировать_данные(путь_к_папке, имя_файла1)

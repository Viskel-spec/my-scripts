from openpyxl import load_workbook
import os

def сопоставить_и_копировать(путь_к_папке, имя_файла1, шаблон_файла2):
    # Загрузка основного файла
    путь_к_файлу1 = os.path.join(путь_к_папке, имя_файла1)
    wb1 = load_workbook(путь_к_файлу1)
    ws1 = wb1.active
    
    # Поиск и открытие второго файла
    второй_файл_найден = False
    for файл in os.listdir(путь_к_папке):
        if файл.endswith(".xlsx") and файл != имя_файла1:
            путь_к_файлу2 = os.path.join(путь_к_папке, файл)
            wb2 = load_workbook(путь_к_файлу2)
            ws2 = wb2.active
            второй_файл_найден = True
            break
    
    if второй_файл_найден:
        # Создаем словарь для отслеживания уже скопированных артикулов
        скопированные_артикулы = set()

        # Сопоставление и копирование данных начиная со второй строки
        for i in range(2, ws1.max_row + 1):
            артикул_первой_таблицы = ws1.cell(row=i, column=1).value
            if артикул_первой_таблицы not in скопированные_артикулы:
                for j in range(2, ws2.max_row + 1):
                    if ws2.cell(row=j, column=1).value == артикул_первой_таблицы:
                        ws2.cell(row=j, column=2).value = ws1.cell(row=i, column=2).value
                        ws2.cell(row=j, column=3).value = ws1.cell(row=i, column=3).value
                        ws2.cell(row=j, column=4).value = ws1.cell(row=i, column=4).value
                        скопированные_артикулы.add(артикул_первой_таблицы)
                        break
    
        # Сохранение изменений во втором файле
        wb2.save(путь_к_файлу2)
        print("Данные успешно скопированы, дублирование предотвращено.")
    else:
        print("Второй файл не найден.")

    # Закрытие файлов
    wb1.close()
    if второй_файл_найден:
        wb2.close()

# Пример использования
путь_к_папке = "C:/Users/Dias/Desktop/dd"
имя_файла1 = "каспи.xlsm"
шаблон_файла2 = "*.xlsx"
сопоставить_и_копировать(путь_к_папке, имя_файла1, шаблон_файла2)

from openpyxl import load_workbook
import os

def копировать_данные(путь_к_папке, имя_файла1):
    путь_к_файлу1 = os.path.join(путь_к_папке, имя_файла1)
    wb1 = load_workbook(путь_к_файлу1, keep_vba=True)
    ws1 = wb1.active

    for файл in os.listdir(путь_к_папке):
        if файл.endswith(".xlsm") and файл != имя_файла1:
            путь_к_файлу2 = os.path.join(путь_к_папке, файл)
            wb2 = load_workbook(путь_к_файлу2, keep_vba=True)

            if "attributes" not in wb2.sheetnames:
                ws2 = wb2.create_sheet("attributes")
            else:
                ws2 = wb2["attributes"]

            headers = {
                "Артикул производителя": 'A',
                "Артикул": 'B',
                "Бренд": 'D',
                "Код изображений": 'E',
                "Пол": 'F',
                "Размер": 'G',
                "Размер производителя": 'G',  # Используем тот же столбец 'G' для примера
                "Материал верха": 'H',
                "Цвет": 'I',
                "Название товара": 'C',  # Добавлен столбец для 'Название товара'
                "Сезон": 'K'  # Добавлен столбец для 'Сезон'
            }
            
            # Поиск заголовков и копирование данных
            for header, column_letter in headers.items():
                column_index = None
                for col in range(1, ws2.max_column + 1):
                    if ws2.cell(row=3, column=col).value == header:
                        column_index = col
                        break
                
                if column_index:
                    # Копирование данных из соответствующего столбца первого файла в найденный столбец второго файла
                    for row in range(2, ws1.max_row + 1):
                        cell_value = ws1.cell(row=row, column=ord(column_letter) - ord('A') + 1).value
                        if cell_value is not None:  # Проверка наличия данных для копирования
                            ws2.cell(row=row+2, column=column_index).value = cell_value

            wb2.save(путь_к_файлу2)
            print("Данные успешно скопированы в лист 'attributes'.")
            break
    else:
        print("Второй файл не найден.")

    wb1.close()

# Пример использования
путь_к_папке = "C:/Users/yessen.biakhmet/Desktop/dd"
имя_файла1 = "таблица1.xlsm"
копировать_данные(путь_к_папке, имя_файла1)

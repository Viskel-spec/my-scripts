import pandas as pd

# Путь к вашему файлу Excel
excel_path = r"C:\\Users\\DIAS.MURATOV\\Desktop\\скрипты\\textParser\\table.xlsx"

# Загрузка данных из столбца A таблицы Excel
try:
    df = pd.read_excel(excel_path, header=None)
except ValueError as e:
    print(e)
    exit()

# Преобразование данных в нужный формат
product_ids = [str(product_id) for product_id in df.iloc[:, 0] if pd.notna(product_id)]

# Вывод данных в консоль (для проверки)
print(product_ids)

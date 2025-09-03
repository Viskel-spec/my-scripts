import os
import pandas as pd

# Задаем базовый путь к файлам
base_path = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2025\04\14"

# Полные пути к файлам
filtered_file = os.path.join(base_path, "filtered_articles.xlsx")
final_list_file = os.path.join(base_path, "список ном с 1С для загрузки на сай.xlsx")

# Чтение файла с отфильтрованными артикулами (с заголовком "Артикул")
df_filtered = pd.read_excel(filtered_file)

# Чтение итогового списка (без заголовков) и присвоение имени столбца "Артикул"
df_final = pd.read_excel(final_list_file, header=None)
df_final.columns = ["Артикул"]

# Фильтрация итогового списка: удаляются те строки, где артикул присутствует в df_filtered
df_final_cleaned = df_final[~df_final["Артикул"].isin(df_filtered["Артикул"])]

# Сохранение очищенного итогового списка в новый файл
output_file = os.path.join(base_path, "итоговый_список.xlsx")
df_final_cleaned.to_excel(output_file, index=False)

print("Обработка завершена. Итоговый список сохранён в:", output_file)

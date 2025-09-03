import os
import pandas as pd

# Задаем базовый путь к файлам
base_path = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2025\04\14"

# Полные пути к файлам
nomenclature_file = os.path.join(base_path, "номенклатура что грузится на сайт.xlsx")
rests_file = os.path.join(base_path, "выгрузка с остатков сайта.xlsx")

# Чтение первой таблицы (без заголовков)
df_nomen = pd.read_excel(nomenclature_file, header=None)
# Задаем имя столбца для артикулов
df_nomen.columns = ["Артикул"]

# Чтение второй таблицы (с заголовками)
df_rests = pd.read_excel(rests_file)
# Если в таблице выгрузки столбцы называются иначе, можно переименовать их, например:
# df_rests.rename(columns={'Нужное_имя_столбца': 'Артикул', 'Нужное_имя_остатка': 'Остаток'}, inplace=True)

# Объединяем таблицы по столбцу "Артикул"
merged_df = pd.merge(df_nomen, df_rests, on="Артикул", how="inner")

# Фильтруем по критерию остатка: от 1 до 3 (включительно)
filtered_df = merged_df[(merged_df["Остаток"] >= 1) & (merged_df["Остаток"] <= 3)]

# Задаем путь для нового файла с результатом
output_file = os.path.join(base_path, "filtered_articles.xlsx")
filtered_df.to_excel(output_file, index=False)

print("Обработка завершена. Результат сохранён в:", output_file)

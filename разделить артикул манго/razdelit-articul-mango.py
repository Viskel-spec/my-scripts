import pandas as pd

# Читаем данные из файла Excel
df = pd.read_excel(r'C:\Users\DIAS.MURATOV\Desktop\mango\new.xlsx')

# Функция для разделения Артикула
def split_artikul(artikul):
    artikul_str = str(artikul)
    size = artikul_str[8:10]  # Извлекаем размер из позиций 6 и 7
    color_code = artikul_str[-2:]  # Извлекаем код цвета из последних двух символов
    main_part = artikul_str[:-4]  # Извлекаем основную часть артикула без последних четырех символов
    return pd.Series([size, f"{main_part}-{color_code}"])

# Применяем функцию и создаем новые столбцы
df[['размер', 'Модифицированный артикул']] = df['Артикул'].apply(split_artikul)

# Записываем результат в новый файл Excel
df.to_excel(r'C:\Users\DIAS.MURATOV\Desktop\mango\processed_file2.xlsx', index=False)

print("Обработка завершена, файл сохранен как 'processed_file.xlsx'")

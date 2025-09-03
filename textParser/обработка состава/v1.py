import pandas as pd
import re

# Словарь для перевода материалов на русский язык (можно пополнять вручную)
material_translation = {
    'cotton': 'хлопок',
    'polyester': 'полиэстер',
    'viscose': 'вискоза',
    'elastane': 'эластан',
    'wool': 'шерсть',
    'polyamide': 'полиамид',
    'nylon': 'нейлон',
    'acrylic': 'акрил',
    'linen': 'лен',
    'silk': 'шелк',
    'leather': 'кожа',
    'polyurethane': 'полиуретан',
    'natural leather': 'натуральная кожа',
    'lyocell': 'лиоцелл',
    'lyocell ™': 'лиоцелл',
    'bovine leather.': 'натуральная кожа',
    # Можно добавлять другие материалы
}

# Функция для обработки описания состава
def process_material(description):
    # Проверяем наличие "Composition" или "Shoeupper"
    if "Composition" in description or "Shoeupper" in description:
        # Извлекаем материалы из строки
        if "Composition:" in description:
            composition_part = description.split("Composition:")[-1].strip()
        elif "Shoeupper:" in description:
            composition_part = description.split("Shoeupper:")[-1].strip()
        else:
            return None

        # Разбиваем строку на составляющие по точкам и запятым
        materials = re.split(r'[.,]', composition_part)

        # Перебираем каждый материал и пытаемся его перевести
        for material in materials:
            material_name = material.strip().lower()
            # Ищем материал в словаре, если есть частичное совпадение
            for key in material_translation:
                if key.lower() in material_name:
                    return material_translation[key]
        
    return None

# Загрузка данных из файла Excel
def load_material_data(file_path):
    return pd.read_excel(file_path)

# Обработка данных и добавление столбца "Состав"
def process_material_data(df):
    df['Состав'] = df['Описание'].apply(process_material)
    return df

# Сохранение обработанного файла
def save_processed_data(df, output_file_path):
    df.to_excel(output_file_path, index=False)

# Основная функция
def main():
    input_file = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data_with_name2.xlsx"  # Укажите путь к вашему файлу с материалами
    output_file = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data_with_names_final.xlsx"  # Укажите путь для сохранения результата

    # Шаг 1: Загрузить данные
    material_df = load_material_data(input_file)

    # Шаг 2: Обработать данные
    processed_df = process_material_data(material_df)

    # Шаг 3: Сохранить обработанные данные
    save_processed_data(processed_df, output_file)

    print(f"Обработанный файл сохранен как {output_file}")

if __name__ == "__main__":
    main()

import pandas as pd

def expand_and_format_data(input_file_path, output_file_path):
    try:
        print("Начало обработки данных...")
        
        # Загрузка данных из файла Excel
        data = pd.read_excel(input_file_path)
        
        # Развертывание данных и корректировка только для столбца 'Артикул'
        expanded_data = []
        for idx, row in data.iterrows():
            article_list = row['ИМ_Выбор цвета'].split(';')
            for article in article_list:
                expanded_data.append({
                    'Артикул': article.replace('_', '/'),  # Замена "_" на "/" только здесь
                    'ИМ_Выбор цвета': row['ИМ_Выбор цвета']  # Сохранение исходного формата
                })
        
        # Создание DataFrame из развернутых данных
        expanded_df = pd.DataFrame(expanded_data)
        
        # Сохранение в новый файл Excel
        expanded_df.to_excel(output_file_path, index=False)

        print("Обработка данных успешно завершена. Файл сохранен: " + output_file_path)
    except Exception as e:
        print("Произошла ошибка при обработке данных:", str(e))

# Пути к файлам могут быть заданы здесь
input_file_path = r'C:\Users\DIAS.MURATOV\Desktop\скрипты\UploadColor\1.xlsx'
output_file_path = r'C:\Users\DIAS.MURATOV\Desktop\скрипты\UploadColor\2.xlsx'

# Вызов функции с указанными путями
expand_and_format_data(input_file_path, output_file_path)

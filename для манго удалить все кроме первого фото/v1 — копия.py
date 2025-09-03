import os

def delete_images_except_with_index(folder_path, index='_1'):
    # Проходим по всем подпапкам указанной папки
    for root, dirs, files in os.walk(folder_path):
        if root == folder_path:
            continue  # Пропускаем саму корневую папку
        images = [f for f in files if f.lower().endswith(('png', 'jpg', 'jpeg', 'bmp', 'gif'))]
        if images:
            for image in images:
                # Удаляем изображение, если в его названии нет указанного индекса
                if index not in image:
                    os.remove(os.path.join(root, image))
                    print(f"Удален файл: {os.path.join(root, image)}")

# Пример использования
folder_path = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2024_Mango\07\30\kaspi\templates\для женщин\Сумка\images — копия"
delete_images_except_with_index(folder_path)

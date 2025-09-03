import os

def delete_images_except_first(folder_path):
    # Проходим по всем подпапкам указанной папки
    for root, dirs, files in os.walk(folder_path):
        if root == folder_path:
            continue  # Пропускаем саму корневую папку
        images = [f for f in files if f.lower().endswith(('png', 'jpg', 'jpeg', 'bmp', 'gif'))]
        if images:
            # Сортируем изображения, чтобы гарантировать правильный порядок
            images.sort()
            # Оставляем первое изображение и удаляем остальные
            for image in images[2:]:
                os.remove(os.path.join(root, image))
                print(f"Удален файл: {os.path.join(root, image)}")

# Пример использования
folder_path = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2024_Mango\07\30\kaspi\templates\для женщин\Юбка\images — копия"
delete_images_except_first(folder_path)

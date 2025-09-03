import requests
from bs4 import BeautifulSoup
import os

def download_image(image_url, save_path):
    # Отправляем запрос на скачивание изображения
    response = requests.get(image_url, stream=True)
    if response.status_code == 200:
        # Определяем расширение файла на основе Content-Type
        content_type = response.headers['Content-Type']
        if 'image/jpeg' in content_type or 'image/jpg' in content_type:
            extension = '.jpg'
        elif 'image/png' in content_type:
            extension = '.png'
        else:
            extension = ''  # или задайте дефолтное расширение, если нужно
        
        # Если расширение не определено, пытаемся извлечь его из URL
        if not extension:
            file_name = image_url.split('/')[-1].split('?')[0]
            save_path = os.path.join(save_path, file_name)
        else:
            save_path += extension
        
        # Сохраняем изображение
        with open(save_path, 'wb') as file:
            for chunk in response.iter_content(1024):
                file.write(chunk)
        print(f'Image downloaded successfully: {save_path}')
    else:
        print(f'Failed to download image: {image_url}')

def find_and_download_images(url, search_text):
    try:
        # Получаем содержимое страницы
        response = requests.get(url)
        soup = BeautifulSoup(response.text, 'html.parser')

        # Создаем директорию для скачанных изображений, если она не существует
        images_dir = 'downloaded_images'
        if not os.path.exists(images_dir):
            os.makedirs(images_dir)

        # Ищем все теги img
        images = soup.find_all('img')
        for img in images:
            img_url = img.get('src')
            if search_text in img_url:
                # Определяем путь для сохранения файла
                file_name = img_url.split('/')[-1].split('?')[0]
                save_path = os.path.join(images_dir, file_name)
                # Скачиваем и сохраняем изображение
                download_image(img_url, save_path)
    except Exception as e:
        print(f'An error occurred: {e}')

# Пример использования
url = 'https://example.com'
search_text = 'your_search_text_here'
find_and_download_images(url, search_text)


#Версия 1. Пока умеет только скачивать фото с конкретной страницы. Надо казать какое именно фото
import requests
from bs4 import BeautifulSoup
import os

# Функция для скачивания изображения по URL
def download_image(image_url, save_dir, image_name):
    # Полный путь для сохранения изображения
    save_path = os.path.join(save_dir, image_name)
    # Отправляем запрос на скачивание изображения
    response = requests.get(image_url, stream=True)
    if response.status_code == 200:
        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        print(f"Изображение {image_name} скачано по пути: {save_path}")
    else:
        print(f"Ошибка при скачивании изображения {image_url}")

# Функция для поиска и загрузки изображений товаров по артикулу
def download_images_by_product_id(product_id):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://shop.mango.com/',
    }
    
    search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
    
    # Создаем директорию для изображений, если она не существует
    save_dir = f'images_{product_id}'
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    # Отправляем GET-запрос с заголовками
    response = requests.get(search_url, headers=headers)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        images = soup.find_all('img')
        for index, img in enumerate(images):
            img_url = img.get('src')
            if img_url:
                print(f"Найдено изображение: {img_url}")
                # Вызываем функцию для скачивания каждого изображения
                image_name = f"product_{product_id}_{index}.jpg"  # Генерируем имя файла
                download_image(img_url, save_dir, image_name)
    else:
        print("Ошибка при выполнении запроса")

# Пример использования
product_id = "67046327"
download_images_by_product_id(product_id)

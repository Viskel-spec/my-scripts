import requests
from bs4 import BeautifulSoup
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Инициализируйте сессию запросов
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36',
})

# Функция для скачивания изображений по URL
def download_image(image_url, save_dir, image_name):
    try:
        response = session.get(image_url, stream=True)
        if response.status_code == 200:
            save_path = os.path.join(save_dir, image_name)
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            print(f"Изображение {image_name} скачано по пути: {save_path}")
    except Exception as e:
        print(f"Произошла ошибка при скачивании изображения {image_url}: {e}")

# Основная функция для поиска и скачивания изображений по артикулу продукта
def download_images_by_product_ids(product_ids):
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    for product_id in product_ids:
        try:
            search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
            driver.get(search_url)
            time.sleep(5)  # Даем странице время на загрузку
            rendered_images_block = driver.find_element(By.ID, 'renderedImages')
            images = rendered_images_block.find_elements(By.TAG_NAME, 'img')
            save_dir = os.path.join('downloaded_images', product_id)
            os.makedirs(save_dir, exist_ok=True)
            for index, image in enumerate(images):
                img_url = image.get_attribute('src')
                if img_url:
                    download_image(img_url, save_dir, f"{product_id}_{index}.jpg")
        except Exception as e:
            print(f"Произошла ошибка при обработке продукта {product_id}: {e}")
    driver.quit()

# Список артикулов продуктов для скачивания изображений
product_ids = ["67046327", "67045744", "67035749"]
download_images_by_product_ids(product_ids)


#Отличная версия. Скачивает все фото по нужным артикулам
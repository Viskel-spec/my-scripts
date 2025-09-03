import requests
from bs4 import BeautifulSoup
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
import concurrent.futures

# Инициализируйте сессию запросов
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0',
})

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

def download_images_by_product_id_and_color(product_ids_with_colors):
    driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()))
    base_save_dir = r'C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2024_Mango\12\05\kaspi\img'  # Базовый путь для сохранения изображений

    for product_id_with_color in product_ids_with_colors:
        product_id, color_code = product_id_with_color.split('-')
        search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
        try:
            print(f"Загрузка страницы: {search_url}")
            driver.get(search_url)
            time.sleep(7)  # Увеличено время ожидания для полной загрузки страницы
            
            # Проверка и обновление URL
            current_url = driver.current_url
            if f"{product_id}?c={color_code}" not in current_url:
                print(f"Неправильный цвет в URL. Обновление URL для продукта {product_id_with_color}")
                correct_url = current_url.split('?')[0] + f"?c={color_code}"
                driver.get(correct_url)
                time.sleep(7)  # Увеличено время ожидания для полной загрузки страницы
            
            # Поиск изображений
            print(f"Поиск изображений для продукта {product_id_with_color}")
            images = driver.find_elements(By.CSS_SELECTOR, 'img.ImageGrid_image__rNegV')
            print(f"Найдено {len(images)} изображений для продукта {product_id_with_color}")
            
            save_dir = os.path.join(base_save_dir, product_id_with_color)
            os.makedirs(save_dir, exist_ok=True)
            
            for index, image in enumerate(images):
                img_url = image.get_attribute('src')
                if img_url and img_url.startswith('http'):
                    download_image(img_url, save_dir, f"{product_id_with_color}_{index}.jpg")
                    
        except Exception as e:
            print(f"Не удалось загрузить контент для продукта {product_id_with_color}: {e}")
    driver.quit()


def divide_workload(product_ids_with_colors, num_threads):
    for i in range(0, len(product_ids_with_colors), num_threads):
        yield product_ids_with_colors[i:i + num_threads]

if __name__ == "__main__":
    product_ids_with_colors = ['77914025-TO', '87950231-32', '87190449-99'] # Список продуктов
    divided_workloads = list(divide_workload(product_ids_with_colors, len(product_ids_with_colors) // 1))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as executor:
        executor.map(download_images_by_product_id_and_color, divided_workloads)

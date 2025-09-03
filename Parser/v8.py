import requests
from bs4 import BeautifulSoup
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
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
def download_images_by_product_ids_and_colors(product_ids_with_colors):
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    for product_id_with_color in product_ids_with_colors:
        product_id, color_code = product_id_with_color.split('-')
        search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
        driver.get(search_url)
        time.sleep(5)  # Даем странице время на загрузку
        
        color_button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, f"//*[@id='{color_code}']")))
        driver.execute_script("arguments[0].click();", color_button)
        
        # После обновления страницы продолжаем скачивание изображений
        images = driver.find_elements(By.ID, 'renderedImages')
        if images:
            images = images[0].find_elements(By.TAG_NAME, 'img')
        save_dir = os.path.join('downloaded_images', product_id_with_color)
        os.makedirs(save_dir, exist_ok=True)
        for index, image in enumerate(images):
            img_url = image.get_attribute('src')
            if img_url and img_url.startswith('http'):
                download_image(img_url, save_dir, f"{product_id_with_color}_{index}.jpg")
    driver.quit()

# Список артикулов продуктов для скачивания изображений
product_ids_with_colors = ["67096334-99", "67096334-70", "67065733-37", "67065733-88"]
download_images_by_product_ids_and_colors(product_ids_with_colors)


#Скачивает все фото по артикулам и учитывает цвет. Отличная версия. Почти финал


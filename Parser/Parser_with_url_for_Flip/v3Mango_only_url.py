import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import concurrent.futures
import pandas as pd
import os
import time
import logging
from datetime import timedelta

# Инициализация логирования
logging.basicConfig(filename='image_scraper.log', level=logging.INFO, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Инициализация сессии requests
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36',
})

# Словарь для хранения URL изображений по продуктам
image_details = {}

def save_image_url(image_url, product_id_with_color):
    try:
        if product_id_with_color not in image_details:
            image_details[product_id_with_color] = []
        image_details[product_id_with_color].append(image_url)
    except Exception as e:
        logging.error(f"Ошибка сохранения URL изображения {image_url} для продукта {product_id_with_color}: {e}")

def download_images_by_product_id_and_color(product_ids_with_colors, start_time, total_products):
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    for product_id_with_color in product_ids_with_colors:
        product_id, color_code = product_id_with_color.split('-')
        search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
        try:
            driver.get(search_url)
            time.sleep(4)
            
            color_button = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, f"//*[@id='{color_code}']")))
            driver.execute_script("arguments[0].click();", color_button)

            images = driver.find_elements(By.ID, 'renderedImages')
            if images:
                images = images[0].find_elements(By.TAG_NAME, 'img')
            
            for index, image in enumerate(images):
                img_url = image.get_attribute('src')
                if img_url and img_url.startswith('http'):
                    save_image_url(img_url, product_id_with_color)
            
            # Сохранение данных в Excel после каждой итерации
            save_to_excel()

            # Вывод оставшегося времени
            elapsed_time = time.time() - start_time
            remaining_time = (elapsed_time / len(image_details)) * (total_products - len(image_details))
            print(f"Оставшееся время: {timedelta(seconds=remaining_time)}")
            
        except Exception as e:
            logging.error(f"Не удалось загрузить контент для продукта {product_id_with_color}: {e}")
    driver.quit()

def divide_workload(product_ids_with_colors, num_threads):
    for i in range(0, len(product_ids_with_colors), num_threads):
        yield product_ids_with_colors[i:i + num_threads]

def save_to_excel():
    excel_data = []
    for product, urls in image_details.items():
        row = {'Артикул': product}
        for i, url in enumerate(urls, start=1):
            row[f'Фото {i}'] = url
        excel_data.append(row)

    df = pd.DataFrame(excel_data)
    df.to_excel(r'C:\Users\DIAS.MURATOV\Desktop\скрипты\Parser\Parser_with_url_for_Flip\url.xlsx', index=False)
    logging.info("URL-адреса загруженных изображений сохранены в 'image_urls.xlsx'")
    print("URL-адреса загруженных изображений сохранены в 'image_urls.xlsx'")

if __name__ == "__main__":
    start_time = time.time()
    product_ids_with_colors = ['67007139-43', '67008664-TS', '67018649-07', '67019061-TO']

    divided_workloads = list(divide_workload(product_ids_with_colors, len(product_ids_with_colors) // 2))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(download_images_by_product_id_and_color, workload, start_time, len(product_ids_with_colors)) for workload in divided_workloads]
        concurrent.futures.wait(futures)
    
    # Вывод общего времени выполнения
    total_time = time.time() - start_time
    print(f"Общее время выполнения: {timedelta(seconds=total_time)}")
    logging.info(f"Общее время выполнения: {timedelta(seconds=total_time)}")

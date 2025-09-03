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

# Инициализируйте сессию запросов
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36',
})

# Dictionary to store image URLs grouped by product
image_details = {}

def download_image(image_url, save_dir, image_name, product_id_with_color):
    try:
        response = session.get(image_url, stream=True)
        if response.status_code == 200:
            save_path = os.path.join(save_dir, image_name)
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            print(f"Изображение {image_name} скачано по пути: {save_path}")
            # Append image details to the dictionary under their product ID
            if product_id_with_color not in image_details:
                image_details[product_id_with_color] = []
            image_details[product_id_with_color].append(image_url)
    except Exception as e:
        print(f"Произошла ошибка при скачивании изображения {image_url}: {e}")

def download_images_by_product_id_and_color(product_ids_with_colors):
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    for product_id_with_color in product_ids_with_colors:
        product_id, color_code = product_id_with_color.split('-')
        search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
        driver.get(search_url)
        time.sleep(5)
        
        color_button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, f"//*[@id='{color_code}']")))
        driver.execute_script("arguments[0].click();", color_button)

        images = driver.find_elements(By.ID, 'renderedImages')
        if images:
            images = images[0].find_elements(By.TAG_NAME, 'img')
        save_dir = os.path.join('downloaded_images', product_id_with_color)
        os.makedirs(save_dir, exist_ok=True)
        for index, image in enumerate(images):
            img_url = image.get_attribute('src')
            if img_url and img_url.startswith('http'):
                download_image(img_url, save_dir, f"{product_id_with_color}_{index}.jpg", product_id_with_color)
    driver.quit()

def divide_workload(product_ids_with_colors, num_threads):
    for i in range(0, len(product_ids_with_colors), num_threads):
        yield product_ids_with_colors[i:i + num_threads]

if __name__ == "__main__":
    product_ids_with_colors = ['67017707-14', '67017709-02', '67037704-01', '67056728-05', '67039037-TO', '67056729-56', '67088637-05', '67088637-69', '67075747-99', '67097120-07'] # Список продуктов
    divided_workloads = list(divide_workload(product_ids_with_colors, len(product_ids_with_colors) // 8))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(download_images_by_product_id_and_color, divided_workloads)
    
    # Transform the dictionary into the desired Excel format
    excel_data = []
    for product, urls in image_details.items():
        row = {'Артикул': product}
        for i, url in enumerate(urls, start=1):
            row[f'Фото {i}'] = url
        excel_data.append(row)

    df = pd.DataFrame(excel_data)
    df.to_excel('image_urls.xlsx', index=False)
    print("URLs of downloaded images are saved in 'image_urls.xlsx'")

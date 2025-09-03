import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
import concurrent.futures
import pandas as pd
import os
import time
import logging
from datetime import timedelta

# Настройка логирования
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler('image_scraper.log'),
                        logging.StreamHandler()  # Добавляет вывод в консоль
                    ])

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
        logging.info(f"Сохранен URL изображения {image_url} для продукта {product_id_with_color}")
    except Exception as e:
        logging.error(f"Ошибка сохранения URL изображения {image_url} для продукта {product_id_with_color}: {e}")

def download_images_by_product_id_and_color(product_ids_with_colors, start_time, total_products):
    driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()))
    for product_id_with_color in product_ids_with_colors:
        product_id, color_code = product_id_with_color.split('-')
        search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
        try:
            logging.info(f"Загрузка страницы: {search_url}")
            driver.get(search_url)
            time.sleep(7)  # Увеличено время ожидания для полной загрузки страницы
            
            # Проверка и обновление URL
            current_url = driver.current_url
            if f"{product_id}?c={color_code}" not in current_url:
                logging.info(f"Неправильный цвет в URL. Обновление URL для продукта {product_id_with_color}")
                correct_url = current_url.split('?')[0] + f"?c={color_code}"
                driver.get(correct_url)
                time.sleep(7)  # Увеличено время ожидания для полной загрузки страницы
            
            # Поиск изображений
            logging.info(f"Поиск изображений для продукта {product_id_with_color}")
            images = driver.find_elements(By.CSS_SELECTOR, 'img.ImageGrid_image__rNegV')
            logging.info(f"Найдено {len(images)} изображений для продукта {product_id_with_color}")
            for index, image in enumerate(images):
                img_url = image.get_attribute('src')
                if img_url and img_url.startswith('http'):
                    save_image_url(img_url, product_id_with_color)

            # Сохранение данных в Excel после каждой итерации
            logging.info(f"Сохранение данных в Excel для продукта {product_id_with_color}")
            save_to_excel()

            # Вывод оставшегося времени
            elapsed_time = time.time() - start_time
            remaining_time = (elapsed_time / len(image_details)) * (total_products - len(image_details))
            logging.info(f"Оставшееся время: {timedelta(seconds=remaining_time)}")
            print(f"Оставшееся время: {timedelta(seconds=remaining_time)}")
            
        except Exception as e:
            logging.error(f"Не удалось загрузить контент для продукта {product_id_with_color}: {e}")
    driver.quit()

def divide_workload(product_ids_with_colors, num_threads):
    for i in range(0, len(product_ids_with_colors), num_threads):
        yield product_ids_with_colors[i:i + num_threads]

def save_to_excel():
    try:
        excel_data = []
        for product, urls in image_details.items():
            row = {'Артикул': product}
            for i, url in enumerate(urls, start=1):
                row[f'Фото {i}'] = url
            excel_data.append(row)

        df = pd.DataFrame(excel_data)
        output_path = r'C:\Users\DIAS.MURATOV\Desktop\скрипты\Parser\Parser_with_url_for_Flip\url.xlsx'
        os.makedirs(os.path.dirname(output_path), exist_ok=True)  # Создать директорию, если не существует
        df.to_excel(output_path, index=False)
        logging.info("URL-адреса загруженных изображений сохранены в 'url.xlsx'")
        print("URL-адреса загруженных изображений сохранены в 'url.xlsx'")
    except Exception as e:
        logging.error(f"Ошибка при сохранении данных в Excel: {e}")

if __name__ == "__main__":
    start_time = time.time()
    product_ids_with_colors = ['67057703-CU', '67050486-99', '77000260-CU', '77040267-11', '77040267-99', '77010293-05', '77010293-CU', '77070354-01', '77050265-99', '77010270-99', '77040292-05', '77010294-01', '77010269-09', '77010269-99', '77040255-CU', '77040284-05', '77040284-32', '77040285-05', '77040287-PL', '77050291-OR', '77050274-99', '77050255-80', '77050264-11', '77050289-05', '77010295-01', '77010295-99', '67018643-12', '67018649-07', '67018650-43', '67068641-05', '67068648-99', '67098638-52', '67028645-02', '67028653-56', '67045739-11', '67045739-88', '67008647-52', '67008649-52', '67098637-70', '67058639-11', '67058639-81', '67069224-56', '67089227-92', '67098636-52', '67037125-08', '67037125-43', '67078641-52', '67037125-99', '67058640-52', '67088643-43', '67057913-31', '67059231-02', '67008657-99', '67008658-02', '67059225-56', '67068643-52', '67028653-70', '67028654-37', '67038641-05', '67078644-52', '67059225-03', '67089223-56', '67099222-37', '67099222-56', '67099223-56', '67028641-70', '67028642-02', '67039044-30', '67098639-70', '67059229-99', '67059229-37', '67069229-99', '67038640-52', '67039038-57', '67019405-08', '67039037-TO', '67019405-50', '67019405-99', '67039036-TO', '67069404-37', '67069404-99', '67098642-70', '67098642-52', '67049234-14', '67009237-99', '67009238-20', '67068651-37', '77040385-43', '77050563-56', '77080369-01', '67049233-99', '77040370-01', '67059229-01', '77000386-88', '77020385-20', '67038647-07', '77040366-02', '77090383-20', '77000570-81', '77000571-08', '77000571-37', '77000571-56', '77010568-11', '77010568-37', '77050384-01', '67039233-99', '67069229-01', '67099232-23', '67038272-99', '67079232-14', '77060353-99', '77060353-82', '77090356-05', '77090356-09', '77090356-99', '77040254-57', '77050579-81', '77080343-88', '77040380-88', '77060353-05', '77060353-50', '77090341-99', '77090352-99', '77090352-43', '77010259-OR', '77060365-70', '77090341-01', '77090341-50', '77090341-92', '77060335-05', '77080363-99', '77080363-88', '77020362-30', '77020362-70', '77020362-99', '77060365-52', '77050630-43', '77090356-88', '77090608-52', '77090608-70', '77920622-92', '77000231-20', '77000250-52', '77030564-02', '77040569-52', '77040570-05', '77050239-56', '77050259-52', '77070565-87', '77080582-37', '77080582-80', '77060335-53', '77060335-99', '77010352-02', '77020251-01', '77020251-08', '77020251-56', '77020251-70', '77070327-CU', '77080328-56', '77080328-CU', '77090327-56', '77090327-CU', '77060565-99', '77090563-99', '77010265-CU', '77010267-03', '77020380-88', '77060354-52', '67008649-14', '77030381-05', '77040341-05', '77040372-01', '77040379-20', '77000385-PL', '77000381-88', '77020334-TC', '77030380-88', '77000359-TC', '77000380-01', '77010358-01', '77070349-02', '77070371-TC', '77090344-43', '77090600-TM', '77090601-TM', '77040372-99', '77050254-57', '77050364-TC', '77060350-37', '77070584-01', '77070590-05', '77080354-TN', '77010361-01', '77070330-99', '77090371-TC', '77040268-CU', '77010569-38', '77010569-31', '77010570-92', '77010569-05', '77040565-37', '77090561-25', '77010203-55', '77040253-02', '77010203-07', '77010203-01', '77080365-70', '77085628-02', '77080345-02', '77080365-43', '77050345-85', '77090361-43', '77090361-56', '77020356-TC', '77010378-99', '77080383-20', '77020335-01', '77040383-43', '77050283-82', '77050379-20', '77060382-TM', '77040268-37', '77040262-CU', '77040263-CU', '77020329-37', '77020622-52', '77010352-95', '77010352-81', '77010267-30', '77020324-05', '77020325-CU', '77020327-37', '77020328-CU', '77020324-CU', '77020325-05', '77010381-05', '77090592-02', '77040565-15', '77000258-65', '67048644-70', '67039034-57', '67935738-02', '77020362-05', '77070383-20', '77040355-02']

    divided_workloads = list(divide_workload(product_ids_with_colors, len(product_ids_with_colors) // 8))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(download_images_by_product_id_and_color, workload, start_time, len(product_ids_with_colors)) for workload in divided_workloads]
        concurrent.futures.wait(futures)
    
    # Вывод общего времени выполнения
    total_time = time.time() - start_time
    print(f"Общее время выполнения: {timedelta(seconds=total_time)}")
    logging.info(f"Общее время выполнения: {timedelta(seconds=total_time)}")

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import requests
import os
from PIL import Image
from io import BytesIO

# Путь для сохранения изображений
save_dir = "downloaded_images"
os.makedirs(save_dir, exist_ok=True)

# Функция для скачивания и сохранения изображения
def download_image(image_url, save_dir, index, page_index):
    try:
        response = requests.get(image_url)
        if response.status_code == 200 and 'image' in response.headers['Content-Type']:
            img = Image.open(BytesIO(response.content))
            img.save(os.path.join(save_dir, f'page_{page_index}_image_{index}.jpg'))
        else:
            print(f'Не удалось скачать изображение по URL: {image_url}')
    except Exception as e:
        print(f'Произошла ошибка при скачивании изображения: {e}')

# Список URL страниц для скачивания изображений
page_urls = [
    'https://shop.mango.com/kz/%D0%B6%D0%B5%D0%BD%D1%81%D0%BA%D0%B0%D1%8F/%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B8-%D0%B8-%D1%80%D1%83%D0%B1%D0%B0%D1%88%D0%BA%D0%B8-%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B8/%D0%BF%D1%80%D0%B8%D0%BD%D1%82%D0%BE%D0%B2%D0%B0%D0%BD%D0%BD%D0%B0%D1%8F-%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B0-%D1%81-%D0%B0%D0%BC%D0%B5%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%BE%D0%B8-%D0%BF%D1%80%D0%BE%D0%B8%D0%BC%D0%BE%D0%B8_67056341.html?c=88',
    'https://shop.mango.com/kz/%D0%BC%D1%83%D0%B6%D1%81%D0%BA%D0%B0%D1%8F/%D1%84%D1%83%D1%82%D0%B1%D0%BE%D0%BB%D0%BA%D0%B8-%D0%B1%D0%B0%D0%B7%D0%BE%D0%B2%D1%8B%D0%B5/%D1%84%D1%83%D1%82%D0%B1%D0%BE%D0%BB%D0%BA%D0%B0-%D0%B8%D0%B7-%D1%82%D0%BE%D0%BD%D0%BA%D0%BE%D0%B3%D0%BE-%D1%82%D1%80%D0%B8%D0%BA%D0%BE%D1%82%D0%B0%D0%B6%D0%B0_67046314.html?c=01'
]

# Инициализируйте драйвер браузера
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))

for page_index, page_url in enumerate(page_urls):
    try:
        # Откройте страницу
        driver.get(page_url)
        
        # Подождите, пока все изображения не будут загружены
        time.sleep(10)  # Время ожидания может быть изменено
        
        # Найдите все элементы img на странице
        images = driver.find_elements(By.TAG_NAME, 'img')
        
        # Скачайте каждое изображение
        for index, image in enumerate(images):
            image_url = image.get_attribute('src')
            if image_url:  # Убедитесь, что URL действительно существует
                download_image(image_url, save_dir, index, page_index)
    except Exception as e:
        print(f'Произошла ошибка на странице {page_url}: {e}')

driver.quit()

print(f'Изображения были успешно скачаны в директорию: {save_dir}')

#Работает. Ищет два товара
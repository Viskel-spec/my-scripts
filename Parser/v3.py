from selenium import webdriver
from bs4 import BeautifulSoup
import os
import requests
from urllib.parse import urljoin
import time

def download_image(url, filename):
    try:
        response = requests.get(url)
        if response.status_code == 200:
            with open(filename, 'wb') as f:
                f.write(response.content)
            print(f"Изображение успешно скачано как {filename}")
        else:
            print(f"Ошибка при загрузке изображения. Код состояния: {response.status_code}")
    except Exception as e:
        print(f"Ошибка при загрузке изображения: {str(e)}")

def parse_and_download_images(url):
    try:
        # Задержка перед открытием страницы
        time.sleep(0.17)
        
        driver = webdriver.Chrome()
        driver.get(url)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        img_tags = soup.find_all('img')
        for idx, img in enumerate(img_tags, start=1):
            img_url = img.get('src')
            if img_url:
                abs_img_url = urljoin(url, img_url)
                img_filename = os.path.join(os.path.dirname(__file__), f"image_{idx}.jpg")
                download_image(abs_img_url, img_filename)
                time.sleep(0.17)  # Пауза в 170 миллисекунд
            else:
                print(f"Не удалось получить URL для изображения {idx}")
        driver.quit()
    except Exception as e:
        print(f"Ошибка при парсинге и загрузке изображений: {str(e)}")

if __name__ == "__main__":
    url = "https://shop.mango.com/kz/%D0%B6%D0%B5%D0%BD%D1%81%D0%BA%D0%B0%D1%8F/%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B8-%D0%B8-%D1%80%D1%83%D0%B1%D0%B0%D1%88%D0%BA%D0%B8-%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B8/%D0%BF%D1%80%D0%B8%D0%BD%D1%82%D0%BE%D0%B2%D0%B0%D0%BD%D0%BD%D0%B0%D1%8F-%D0%B1%D0%BB%D1%83%D0%B7%D0%BA%D0%B0-%D1%81-%D0%B0%D0%BC%D0%B5%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%BE%D0%B8-%D0%BF%D1%80%D0%BE%D0%B8%D0%BC%D0%BE%D0%B8_67056341.html?c=88"
    parse_and_download_images(url)


#Работает. Но ищет только 1 товар и не создает папки
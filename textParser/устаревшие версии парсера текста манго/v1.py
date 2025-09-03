from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time

def fetch_data(product_ids):
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    
    all_data = []
    
    try:
        for product_id in product_ids:
            url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"
            driver.get(url)
            
            # Даём странице время для загрузки
            time.sleep(5)  # Подождите несколько секунд (адаптируйте при необходимости)
            
            # Прокрутка до самого низа страницы
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)  # Подождите несколько секунд после прокрутки (адаптируйте при необходимости)
            
            # Ищем все элементы с классом 'text-body-m'
            description_elements = driver.find_elements(By.CSS_SELECTOR, "p.text-body-m")
            
            # Перебираем найденные элементы
            for element in description_elements:
                # Проверяем, содержится ли в тексте элемента "Войдите в систему и наслаждайтесь персонализированным шопингом"
                if "Войдите в систему и наслаждайтесь персонализированным шопингом" in element.text:
                    continue  # Пропускаем текущий элемент и переходим к следующему
                else:
                    # Находим страну производства, предполагая, что она находится в следующем элементе
                    production_country_element = None
                    try:
                        production_country_element = element.find_element(By.XPATH, "./following-sibling::p[@class='text-body-s']")
                    except:
                        pass
                    
                    # Если страна производства была найдена, то получаем ее текст
                    production_country_text = production_country_element.text if production_country_element else "Не найдено"
                    
                    description_text = element.text
                    all_data.append([product_id, description_text, production_country_text])
                    # Прерываем цикл, так как нашли нужные данные
                    break
    finally:
        driver.quit()
    
    return all_data

# Пример использования с несколькими артикулами
product_ids = ["67065733", "67010466"]  # Список артикулов
data = fetch_data(product_ids)

# Создание DataFrame и сохранение в Excel
df = pd.DataFrame(data, columns=["Артикул", "Описание", "Страна производства"])
excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\Parser\extracted_data.xlsx"  # Измените на ваш путь
df.to_excel(excel_path, index=False)

print(f"Данные сохранены в файл: {excel_path}")

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures
import re
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 30)  # Увеличено время ожидания до 30 секунд

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Парсинг названия сумки
            try:
                title_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "h1.ProductDetail_title___WrC_"))
                )
                title = title_element.text.strip()
            except Exception as e:
                title = f"Название не найдено: {e}"

            # Поиск элемента описания через CSS-селектор
            try:
                description_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div#pdp-description p:last-of-type"))
                )
                description = description_element.text.strip()
            except Exception as e:
                description = f"Описание не найдено: {e}"

            # Нажатие на кнопку для раскрытия раздела "Состав, происхождение и уход"
            try:
                toggle_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "div.Element_title__W_VE0"))
                )
                toggle_button.click()
                logging.info(f"Кнопка для раскрытия состава, происхождения и ухода нажата для артикула {product_id}")
            except Exception as e:
                logging.error(f"Не удалось нажать на кнопку для артикула {product_id}: {e}")
                continue

            # Поиск блока страны производства
            try:
                country_block = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.OriginCountries_originCountriesWrapper__deo5Z"))
                )
                logging.info(f"Блок с классом OriginCountries_originCountriesWrapper__deo5Z найден для артикула {product_id}")

                # Теперь ищем параграф внутри блока
                try:
                    country_element = country_block.find_element(By.CSS_SELECTOR, "p.texts_bodyS__iL87e")
                    country_text = country_element.text.strip()

                    # Убираем все до двоеточия, включая двоеточие, и оставляем только страну
                    if ":" in country_text:
                        country = country_text.split(":")[1].strip()
                    else:
                        country = country_text
                    
                    logging.info(f"Строка со страной производства найдена: {country} для артикула {product_id}")
                except Exception as e:
                    country = f"Параграф с классом texts_bodyS__iL87e не найден: {e}"

            except Exception as e:
                country = f"Блок страны производства не найден: {e}"
                logging.error(f"Блок с классом OriginCountries_originCountriesWrapper__deo5Z не найден для артикула {product_id}")

            # Парсинг размеров из описания
            depth, width, height = parse_dimensions(description)
            data.append({
                "Артикул": product_id,
                "Название": title,  # Добавляем название
                "Описание": description,
                "Страна производства": country,
                "Глубина": depth,
                "Ширина": width,
                "Высота": height
            })

        except Exception as e:
            logging.error(f"Не удалось загрузить данные для артикула {product_id}: {e}")

    driver.quit()
    return data

def fetch_data_multithreaded(product_ids, num_threads):
    chunk_size = len(product_ids) // num_threads
    product_id_chunks = [product_ids[i:i + chunk_size] for i in range(0, len(product_ids), chunk_size)]

    data = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = [executor.submit(fetch_data_for_ids, chunk) for chunk in product_id_chunks]
        for future in concurrent.futures.as_completed(futures):
            data.extend(future.result())

    return data

def parse_dimensions(description):
    match = re.search(r"(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*cm", description)
    if match:
        depth = float(match.group(1))
        height = float(match.group(2))
        width = float(match.group(3))
        return depth, width, height
    return None, None, None

def main():
    product_ids = ['77005666', '77024058', '77036353', '77046000', '77047689', '77075999']
    
    num_threads = 3

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data9.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

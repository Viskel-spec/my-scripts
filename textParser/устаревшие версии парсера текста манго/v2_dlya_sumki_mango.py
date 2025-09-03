from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures
import re

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 20)

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Нажатие на кнопку для раскрытия скрытых элементов
            try:
                button_element = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button.texts_titleM__GIpml.Element_header__Ac32l"))
                )
                button_element.click()
            except Exception as e:
                print(f"Ошибка при нажатии на кнопку для артикула {product_id}: {e}")

            # Поиск элемента описания через XPath
            try:
                description_element = wait.until(
                    EC.visibility_of_element_located((By.XPATH, "//div[@id='pdp-description']/p[2]"))
                )
                description = description_element.text.strip()
            except:
                description = "Описание не найдено"

            # Поиск элемента страны производства через CSS-селектор
            try:
                country_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.OriginCountries_originCountriesWrapper__deo5Z > p.texts_bodyS__iL87e"))
                )
                country = country_element.text.strip()
            except:
                country = "Страна производства не найдена"

            # Парсинг размеров из описания
            depth, width, height = parse_dimensions(description)
            data.append({
                "Артикул": product_id,
                "Описание": description,
                "Страна производства": country,
                "Глубина": depth,
                "Ширина": width,
                "Высота": height
            })

        except Exception as e:
            print(f"Не удалось загрузить данные для артикула {product_id}: {e}")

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
    product_ids = ['77004023', '77014021', '77024045', '77034053', '77034055', '77034056', '77034057', '77042541']
    
    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data9.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

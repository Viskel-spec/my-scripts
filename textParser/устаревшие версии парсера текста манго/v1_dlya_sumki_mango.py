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

            try:
                description_element = wait.until(
                    EC.visibility_of_element_located((By.XPATH, "//div[@id='pdp-description']/p[2]"))
                )
                description = description_element.text.strip()
            except:
                description = "Описание не найдено"

            try:
                country_element = wait.until(
                    EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'wVYp2')]/p[contains(@class, 'text-body-s')]"))
                )
                country = country_element.text.strip()
            except:
                country = "Страна производства не найдена"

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
    product_ids = ['77000374', '77002009', '77002010', '77002011', '77002012', '77012008', '77020341', '77020389', '77024020', '77024060', '77034055', '77044044', '77050349', '77050365', '77052550', '77063270', '77072549']
    
    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data9.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

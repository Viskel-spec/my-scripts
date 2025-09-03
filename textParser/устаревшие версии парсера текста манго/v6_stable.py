from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 20)  # Увеличение времени ожидания до 20 секунд

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Поиск элемента описания через класс
            try:
                description_element = wait.until(
                    EC.visibility_of_element_located((By.XPATH, "//p[contains(@class, 'text-body-m') and contains(@class, 'wVYp2')]"))
                )
                description = description_element.text.strip()
            except:
                description = "Описание не найдено"

            # Поиск элемента страны производства через класс
            try:
                country_element = wait.until(
                    EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'wVYp2')]/p[contains(@class, 'text-body-s')]"))
                )
                country = country_element.text.strip()
            except:
                country = "Страна производства не найдена"

            data.append({"Артикул": product_id, "Описание": description, "Страна производства": country})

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

def main():
    product_ids = ['67048642', '77000363', '77000368', '77000374']
    
    num_threads = 2

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data10.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

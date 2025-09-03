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
                    EC.visibility_of_element_located((By.XPATH, "//p[contains(@class, 'text-body-s')]"))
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
    product_ids = ['67007139', '67008664', '67018649', '67019061', '67027134', '67028278', '67037138', '67047147', '67057913', '67059229', '67078642', '67957135', '77000224', '77000228', '77000353', '77000355', '77000359', '77000383', '77000388', '77000391', '77000569', '77000590', '77001010', '77010256', '77010260', '77010272', '77010283', '77010286', '77010349', '77010359', '77010364', '77010365', '77010366', '77010367', '77010369', '77010370', '77010381', '77010570', '77010571', '77010586', '77020230', '77020284', '77020346', '77020348', '77020349', '77020350', '77020352', '77020356', '77020357', '77020360', '77020362', '77020366', '77020373', '77020379', '77020386', '77020388', '77020564', '77020568', '77020580', '77020582', '77020583', '77020640', '77022538', '77030334', '77030336', '77030351', '77030360', '77030566', '77030573', '77030581', '77030594', '77040232', '77040250', '77040283', '77040330', '77040331', '77040341', '77040349', '77040355', '77040357', '77040359', '77040365', '77040366', '77040387', '77040389', '77040566', '77040635', '77050253', '77050255', '77050257', '77050265', '77050268', '77050275', '77050276', '77050282', '77050284', '77050287', '77050289', '77050347', '77050359', '77050361', '77050379', '77050385', '77050570', '77050585', '77052006', '77060349', '77060350', '77060356', '77060360', '77060361', '77060367', '77060370', '77060371', '77060372', '77060377', '77060378', '77060382', '77060385', '77060387', '77060570', '77060592', '77060621', '77060629', '77070326', '77070338', '77070347', '77070355', '77070356', '77070359', '77070361', '77070366', '77070383', '77070385', '77070567', '77070568', '77070582', '77070585', '77070621', '77070626', '77070629', '77070638', '77080325', '77080327', '77080355', '77080358', '77080361', '77080363', '77080561', '77080571', '77080585', '77080586', '77080594', '77090323', '77090330', '77090336', '77090343', '77090353', '77090356', '77090360', '77090361', '77090363', '77090379', '77090383', '77090566', '77090571', '77090583', '77090585', '77090593', '77090601', '77090625', '77090628', '77091010', '77920582', '77970606']
    
    num_threads = 7

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data5.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 5)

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

            # Сохранение HTML для отладки
            page_source = driver.page_source
            with open(f'page_source_{product_id}.html', 'w', encoding='utf-8') as f:
                f.write(page_source)
            
            # Поиск элемента описания через CSS-селектор
            try:
                description_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.PropertiesContent_content__T7Hg5 > p:nth-of-type(1)"))
                )
                description = description_element.text.strip()
                print(f"Описание для артикула {product_id}: {description}")
            except Exception as e:
                print(f"Ошибка при поиске описания для артикула {product_id}: {e}")
                description = "Описание не найдено"
            
            # Поиск элемента страны производства через CSS-селектор
            try:
                country_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "div.OriginCountries_originCountriesWrapper__deo5Z > p.texts_bodyS__iL87e"))
                )
                country = country_element.text.strip()
                print(f"Страна производства для артикула {product_id}: {country}")
            except Exception as e:
                print(f"Ошибка при поиске страны производства для артикула {product_id}: {e}")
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
    product_ids = ['67048642', '77000363', '77000368', '77000374', '77000572', '77002008', '77002009', '77002010', '77002011', '77002012', '77003276', '77004016', '77004766', '77010282', '77010283', '77010286', '77010348', '77010349', '77010350', '77010360', '77010363', '77010372', '77012008', '77012919', '77012920', '77012929', '77013264', '77013272', '77013273', '77013666', '77014025', '77014030', '77014032', '77014037', '77015636', '77020333', '77020341', '77020345', '77020355', '77020358', '77020371', '77020374', '77020388', '77020389', '77022915', '77022916', '77022923', '77022938', '77024015', '77024020', '77024021', '77024023', '77024060', '77030348', '77030349', '77030350', '77030351', '77030354', '77030356', '77030358', '77030383', '77030388', '77030581', '77032916', '77032917', '77032924', '77032926', '77033263', '77034011', '77034015', '77034035', '77034055', '77040333', '77040339', '77040347', '77040348', '77040353', '77040354', '77040360', '77040366', '77040377', '77040388', '77040389', '77040580', '77040628', '77040638', '77042006', '77042914', '77042918', '77042919', '77042920', '77042937', '77043264', '77043295', '77044011', '77044024', '77044044', '77044055', '77044763', '77045632', '77045638', '77050276', '77050333', '77050346', '77050349', '77050363', '77050365', '77050373', '77050380', '77050588', '77050589', '77051016', '77052550', '77052915', '77052918', '77052919', '77052922', '77052928', '77053271', '77054021', '77054028', '77054031', '77054032', '77060333', '77060349', '77060355', '77060366', '77060373', '77060377', '77060579', '77060585', '77060586', '77060591', '77060608', '77060625', '77060643', '77062911', '77062917', '77062920', '77062924', '77063262', '77063270', '77063271', '77063275', '77064016', '77064021', '77064047', '77064048', '77064051', '77064060', '77070346', '77070357', '77070362', '77070580', '77070587', '77070625', '77072549', '77072914', '77072917', '77072921', '77073265', '77073270', '77074010', '77074057', '77074067', '77074783', '77080332', '77080340', '77080341', '77080357', '77080360', '77080362', '77080378', '77080389', '77080586', '77080587', '77080625', '77080626', '77082548', '77082921', '77082922', '77082923', '77083259', '77083270', '77083274', '77083294', '77083295', '77084010', '77084014', '77084023', '77084033', '77084035', '77084052', '77085631', '77090334', '77090345', '77090346', '77090347', '77090355', '77090357', '77090358', '77090361', '77090368', '77090370', '77090387', '77090571', '77090586', '77090592', '77090594', '77090642', '77091507', '77092004', '77092547', '77092916', '77092925', '77092927', '77093262', '77093267', '77093278', '77093672', '77094014', '77094047', '77095631', '77850282', '77910363', '77990593']
    
    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data10.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

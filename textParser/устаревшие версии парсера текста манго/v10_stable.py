from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures
from selenium.webdriver.firefox.service import Service
import logging
import time

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def scroll_down(driver):
    """Прокрутка страницы до самого низа, несколько раз для подгрузки контента."""
    scroll_pause_time = 2  # Время ожидания после каждой прокрутки
    scroll_attempts = 5  # Количество попыток прокрутки

    for _ in range(scroll_attempts):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)  # Дать время на подгрузку контента

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Firefox(service=Service())  # Geckodriver должен быть найден автоматически
    wait = WebDriverWait(driver, 7)  # Увеличено время ожидания

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Прокрутка страницы для подгрузки контента
            scroll_down(driver)

            # Парсинг названия товара
            try:
                product_name_element = driver.find_element(By.CSS_SELECTOR, "h1.ProductDetail_title___WrC_")
                product_name = product_name_element.text.strip()
                logging.info(f"Название товара для артикула {product_id}: {product_name}")
            except Exception as e:
                logging.warning(f"Название товара не найдено для артикула {product_id}: {e}")
                product_name = "Название не найдено"

            # Поиск <div> с классами для состава и страны производства
            try:
                div_element = driver.find_element(By.CSS_SELECTOR, "div.PropertiesContent_content__T7Hg5.PropertiesContent_isNotAccordion__2NP4N")

                # Попытка парсинга состава сначала по "Composition", если не найдено — по "Shoeupper"
                try:
                    composition_paragraph = div_element.find_element(By.XPATH, ".//p[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'composition')]")
                    composition_text = composition_paragraph.text.strip()
                except:
                    try:
                        shoeupper_paragraph = div_element.find_element(By.XPATH, ".//p[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'shoeupper')]")
                        composition_text = shoeupper_paragraph.text.strip()
                    except:
                        composition_text = "Описание не найдено"

                # Парсинг страны производства
                try:
                    origin_div = div_element.find_element(By.CSS_SELECTOR, "div.OriginCountries_originCountriesWrapper__deo5Z")
                    country_paragraph = origin_div.find_element(By.CSS_SELECTOR, "p.texts_bodyS__iL87e")
                    country_text = country_paragraph.text.strip()
                except:
                    country_text = "Страна производства не найдена"
                    
            except:
                composition_text = "Div не найден"
                country_text = "Div для страны не найден"

            # Добавляем все данные в список
            data.append({
                "Артикул": product_id,
                "Название товара": product_name,
                "Описание": composition_text,
                "Страна производства": country_text
            })

        except Exception as e:
            logging.error(f"Не удалось загрузить данные для артикула {product_id}: {e}")

    driver.quit()
    return data

def fetch_data_multithreaded(product_ids, num_threads):
    chunk_size = max(1, len(product_ids) // num_threads)  # Избегаем деления на ноль
    product_id_chunks = [product_ids[i:i + chunk_size] for i in range(0, len(product_ids), chunk_size)]

    data = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = [executor.submit(fetch_data_for_ids, chunk) for chunk in product_id_chunks]
        for future in concurrent.futures.as_completed(futures):
            try:
                data.extend(future.result())
            except Exception as e:
                logging.error(f"Ошибка в одном из потоков: {e}")

    return data

def main():
    product_ids = ['77006766', '77007678', '77007679', '77007685', '77007691', '77007716', '77007718', '77007721', '77007730', '77007734', '77007940', '77007941', '77007942', '77014435', '77015655', '77016004', '77016005', '77017706', '77017721', '77017722', '77019060', '77025656', '77025976', '77025977', '77025981', '77026739', '77026752', '77027113', '77027115', '77027651', '77027687', '77027689', '77027699', '77027719', '77028284', '77029060', '77035653', '77036760', '77036762', '77037644', '77037718', '77037719', '77037721', '77037918', '77038266', '77038285', '77039054', '77044795', '77045650', '77046353', '77046720', '77046726', '77046727', '77047650', '77047667', '77047675', '77047721', '77047913', '77047917', '77047928', '77048283', '77052937', '77055970', '77056754', '77056762', '77057649', '77057684', '77057686', '77057711', '77057713', '77057721', '77057923', '77057937', '77058283', '77064788', '77065649', '77065668', '77065674', '77065980', '77067649', '77067663', '77067718', '77067719', '77067921', '77068283', '77069057', '77075664', '77075668', '77076722', '77076755', '77077112', '77077674', '77077719', '77081015', '77085652', '77085966', '77086355', '77086738', '77087113', '77087681', '77087685', '77087937', '77088264', '77088266', '77095974', '77096719', '77096750', '77096760', '77097640', '77097678', '77097686', '77097688', '77097709', '77097715', '77097716', '77097910', '77097914', '77099054', '77927113', '77977112', '77997910', '77007132', '77009040', '77014026', '77017717', '77047114', '77077938', '77087118', '77087912', '77828267']  # И другие артикулы...

    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    # Сохранение данных в Excel
    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data_with_names5.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

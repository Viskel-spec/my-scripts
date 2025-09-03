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
    # Инициализация WebDriver без указания пути к Geckodriver
    driver = webdriver.Firefox(service=Service())  # Geckodriver должен быть найден автоматически
    wait = WebDriverWait(driver, 7)  # Увеличено время ожидания до 15 секунд

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Прокрутка страницы для подгрузки контента
            scroll_down(driver)

            # Проверка наличия <div> с классами для состава
            try:
                div_element = driver.find_element(By.CSS_SELECTOR, "div.PropertiesContent_content__T7Hg5.PropertiesContent_isNotAccordion__2NP4N")
                logging.info(f"Найден элемент <div> с классами для артикула {product_id}.")

                # Поиск параграфа <p> внутри <div> с текстом, содержащим "Composition:"
                try:
                    composition_paragraph = div_element.find_element(By.XPATH, ".//p[contains(text(), 'Composition:')]")
                    composition_text = composition_paragraph.text.strip()
                    logging.info(f"Описание для артикула {product_id}: {composition_text}")
                except Exception as e:
                    logging.warning(f"Параграф с текстом 'Composition:' не найден внутри <div> для артикула {product_id}: {e}")
                    composition_text = "Описание не найдено"
                
                # Поиск <div> с классом OriginCountries_originCountriesWrapper__deo5Z
                try:
                    origin_div = div_element.find_element(By.CSS_SELECTOR, "div.OriginCountries_originCountriesWrapper__deo5Z")
                    logging.info(f"Найден элемент <div> с классом OriginCountries_originCountriesWrapper__deo5Z для артикула {product_id}.")

                    # Поиск <p> внутри этого <div> с классом texts_bodyS__iL87e
                    try:
                        country_paragraph = origin_div.find_element(By.CSS_SELECTOR, "p.texts_bodyS__iL87e")
                        country_text = country_paragraph.text.strip()
                        logging.info(f"Страна производства для артикула {product_id}: {country_text}")
                    except Exception as e:
                        logging.warning(f"Параграф с классом 'texts_bodyS__iL87e' не найден внутри <div> для артикула {product_id}: {e}")
                        country_text = "Страна производства не найдена"
                except Exception as e:
                    logging.warning(f"<div> с классом OriginCountries_originCountriesWrapper__deo5Z не найден для артикула {product_id}: {e}")
                    country_text = "Div для страны не найден"
                    
            except Exception as e:
                logging.warning(f"<div> с классами не найден для артикула {product_id}: {e}")
                composition_text = "Div не найден"
                country_text = "Div для страны не найден"

            data.append({"Артикул": product_id, "Описание": composition_text, "Страна производства": country_text})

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
    product_ids = ['77004016', '77004023', '77004028', '77004029', '77004031', '77004035', '77004037', '77004764', '77004766', '77004769', '77004799', '77004800', '77005644', '77005645', '77005651', '77013272', '77013273', '77013666', '77013668', '77014016', '77014021', '77014025', '77014026', '77014028', '77014034', '77014037', '77014763', '77014767', '77014769', '77014791', '77014792', '77014795', '77014796', '77014798', '77015636', '77015639', '77016723', '77016728', '77020374', '77022008', '77022930', '77023272', '77024012', '77024013', '77024014', '77024019', '77024022', '77024030', '77024045', '77024072', '77024456', '77024762', '77024764', '77025638', '77025650', '77032916', '77032924', '77032927', '77033265', '77034021', '77034022', '77034028', '77034032', '77034035', '77034053', '77034055', '77034056', '77034057', '77034063', '77034065', '77034067', '77034068', '77034073', '77034789', '77034791', '77034795', '77035648', '77035656', '77036725', '77042541', '77043269', '77043295', '77044021', '77044022', '77044029', '77044056', '77044066', '77044073', '77044452', '77044762', '77044763', '77045634', '77045638', '77045651', '77045654', '77045661', '77046725', '77050373', '77051016', '77052915', '77053265', '77053270', '77054021', '77054026', '77054033', '77054037', '77054057', '77054064', '77054070', '77054766', '77055644', '77056342', '77060373', '77061015', '77064015', '77064016', '77064021', '77064026', '77064032', '77064060', '77064069', '77064070', '77064767', '77064786', '77065633', '77065638', '77065653', '77071014', '77072925', '77072926', '77073263', '77073270', '77074021', '77074034', '77074035', '77074039', '77074072', '77074792', '77075634', '77075637', '77081015', '77082926', '77084014', '77084016', '77084021', '77084023', '77084032', '77084033', '77084034', '77084036', '77084060', '77084068', '77084071', '77084072', '77084761', '77084763', '77084792', '77085628', '77085636', '77085638', '77085658', '77090365', '77091013', '77091014', '77092915', '77092924', '77092926', '77093269', '77093278', '77094012', '77094014', '77094024', '77094026', '77094047', '77094056', '77094060', '77094065', '77094070', '77094447', '77094760', '77094763', '77094773', '77095658', '77097640', '77874067', '77910363', '77944758', '77974067', '77974068', '77984021', '77984763', '77994763']  # и т.д.

    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data10.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

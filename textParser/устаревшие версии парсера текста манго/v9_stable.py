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
                
                # Парсинг состава
                try:
                    composition_paragraph = div_element.find_element(By.XPATH, ".//p[contains(text(), 'Composition:')]")
                    composition_text = composition_paragraph.text.strip()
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
    product_ids = ['67098636', '77000370', '77000573', '77000576', '77000577', '77000584', '77000585', '77000602', '77000603', '77002540', '77004020', '77004022', '77004026', '77004034', '77004436', '77004437', '77004439', '77004440', '77004456', '77004457', '77004458', '77004459', '77004460', '77004768', '77004801', '77005153', '77005154', '77005643', '77005656', '77005664', '77005669', '77005670', '77005671', '77005673', '77005674', '77005966', '77005967', '77005979', '77006724', '77006759', '77006765', '77007126', '77010569', '77010570', '77010574', '77010580', '77010581', '77010597', '77010600', '77010601', '77012009', '77012010', '77012539', '77012547', '77012549', '77014018', '77014019', '77014022', '77014436', '77014437', '77014442', '77015976', '77015977', '77016730', '77016734', '77016762', '77020572', '77020577', '77020579', '77020582', '77020596', '77020608', '77022536', '77022539', '77022544', '77022546', '77024017', '77024026', '77024039', '77024040', '77024058', '77024070', '77024074', '77024434', '77024444', '77024445', '77024448', '77024449', '77024451', '77024761', '77024794', '77025151', '77025152', '77025153', '77025653', '77025672', '77025970', '77025971', '77025975', '77026726', '77026762', '77030366', '77030565', '77030576', '77030577', '77030592', '77030617', '77032535', '77032538', '77032542', '77032543', '77032544', '77032922', '77034433', '77034444', '77034447', '77034794', '77035151', '77035654', '77035657', '77035662', '77035667', '77035674', '77035965', '77036356', '77040340', '77040571', '77040587', '77040591', '77040592', '77040609', '77042007', '77042532', '77042534', '77042538', '77042539', '77042543', '77044017', '77044065', '77044068', '77044072', '77044432', '77044433', '77044434', '77044437', '77044442', '77044451', '77044791', '77045647', '77045648', '77045656', '77045672', '77045967', '77050570', '77050586', '77050587', '77050590', '77050591', '77050594', '77050600', '77052532', '77052533', '77052534', '77052536', '77052543', '77052547', '77053293', '77054017', '77054025', '77054069', '77054073', '77054432', '77054440', '77054441', '77054443', '77054760', '77054791', '77055641', '77055648', '77055650', '77055666', '77055668', '77055672', '77055969', '77055974', '77056723', '77056760', '77057706', '77060587', '77062531', '77062533', '77062536', '77062537', '77062538', '77062544', '77062545', '77063295', '77064018', '77064022', '77064028', '77064432', '77064436', '77064443', '77064444', '77064446', '77064448', '77064451', '77064774', '77065148', '77065150', '77065659', '77065968', '77066753', '77066763', '77070356', '77070569', '77070585', '77070586', '77070588', '77070589', '77070598', '77072006', '77072531', '77072532', '77072537', '77072538', '77072541', '77072545', '77074016', '77074031', '77074059', '77074060', '77074069', '77074432', '77074440', '77074442', '77074760', '77074764', '77074765', '77074795', '77075643', '77075648', '77075667', '77075959', '77075985', '77076356', '77076759', '77080388', '77080567', '77080569', '77080570', '77080583', '77080584', '77080585', '77080592', '77080637', '77082531', '77082925', '77083263', '77084019', '77084432', '77084443', '77084794', '77085149', '77085637', '77085645', '77085971', '77085977', '77090335', '77090567', '77090568', '77090580', '77090584', '77090587', '77090607', '77090633', '77092531', '77092537', '77094025', '77094028', '77094029', '77094031', '77094037', '77094058', '77094438', '77094450', '77094793', '77094794', '77094795', '77095152', '77095637', '77095644', '77095670', '77095968', '77097708', '77098262', '77725968', '77774067', '77825968', '77925968', '77945965', '77945967', '77964057', '77970606', '77974033', '77974432', '77980584', '77990585']  # И другие артикулы...

    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    # Сохранение данных в Excel
    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data_with_names.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

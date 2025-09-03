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
    wait = WebDriverWait(driver, 10)  # Увеличено время ожидания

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

            # Парсинг описания товара
            try:
                description_div = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "pdp-description"))
                )
                paragraphs = description_div.find_elements(By.TAG_NAME, "p")
                # Объединяем текст всех параграфов, исключая пустые строки
                description_text = ' '.join([p.text.strip() for p in paragraphs if p.text.strip()])
                logging.info(f"Описание товара для артикула {product_id}: {description_text}")
            except Exception as e:
                logging.warning(f"Описание товара не найдено для артикула {product_id}: {e}")
                description_text = "Описание не найдено"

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
                        composition_text = "Состав не найден"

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
                "Описание товара": description_text,
                "Состав": composition_text,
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
    product_ids = ['77004033', '77007119', '77007123', '77007129', '77007676', '77007683', '77007684', '77007687', '77007693', '77007694', '77007704', '77007722', '77007728', '77007943', '77007951', '77008282', '77008283', '77008284', '77009041', '77009042', '77009043', '77009044', '77009067', '77009079', '77009081', '77009083', '77009084', '77009085', '77009089', '77009244', '77014027', '77017129', '77017692', '77017717', '77017922', '77018269', '77019057', '77019058', '77019061', '77019062', '77019069', '77019070', '77019072', '77019230', '77019242', '77024068', '77025642', '77026352', '77027115', '77027121', '77027668', '77027669', '77027690', '77027697', '77027699', '77027920', '77027925', '77027926', '77028269', '77028278', '77029057', '77029058', '77029061', '77029064', '77029072', '77029075', '77029077', '77029228', '77035999', '77036000', '77036743', '77036750', '77037652', '77037667', '77037687', '77037688', '77037924', '77038268', '77038280', '77039037', '77039040', '77039044', '77039049', '77039052', '77039053', '77039055', '77039058', '77039059', '77039063', '77039064', '77039075', '77039228', '77039246', '77044055', '77046355', '77047113', '77047126', '77047687', '77047715', '77047913', '77047914', '77047928', '77047933', '77048267', '77048268', '77049058', '77049060', '77049062', '77049067', '77049069', '77049074', '77049227', '77049239', '77054026', '77056753', '77057125', '77057126', '77057649', '77057662', '77057916', '77057928', '77057930', '77057932', '77058265', '77059059', '77059061', '77059062', '77059064', '77059227', '77059230', '77059239', '77059409', '77065664', '77067123', '77067645', '77067649', '77067677', '77067678', '77067689', '77067693', '77067694', '77067698', '77067929', '77067930', '77068266', '77068273', '77068277', '77068285', '77069056', '77069059', '77069060', '77069061', '77069062', '77069067', '77069072', '77069234', '77069239', '77074783', '77075152', '77075664', '77075994', '77077118', '77077123', '77077656', '77077664', '77077679', '77077717', '77077914', '77077922', '77077923', '77078266', '77078276', '77079063', '77079064', '77079073', '77079227', '77079228', '77079234', '77079245', '77079406', '77087112', '77087660', '77087662', '77087663', '77087718', '77087914', '77087915', '77087920', '77087929', '77088269', '77088278', '77089055', '77089064', '77089066', '77089074', '77089236', '77089241', '77097112', '77097122', '77097662', '77097684', '77097685', '77097686', '77097913', '77097920', '77097937', '77098267', '77098269', '77099056', '77099058', '77099059', '77099060', '77099061', '77099070', '77099235', '77099244', '77099406', '77998265']  # И другие артикулы... 

    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    # Сохранение данных в Excel
    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\платья.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

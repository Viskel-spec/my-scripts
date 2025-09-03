from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import concurrent.futures
from selenium.webdriver.firefox.service import Service
import logging
import time
import re

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def scroll_down(driver):
    """Прокрутка страницы до самого низа, несколько раз для подгрузки контента."""
    scroll_pause_time = 2  # Время ожидания после каждой прокрутки
    scroll_attempts = 5  # Количество попыток прокрутки

    for _ in range(scroll_attempts):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)  # Дать время на подгрузку контента

def parse_dimensions(description):
    # Логика поиска точно как в дополнительном скрипте, но теперь дополнена для (Длина x Высота x Ширина)
    # Шаблон ищет "число x число x число cm" с опциональной частью "(Длина x Высота x Ширина)"
    pattern = r"(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*cm(?:\s*\(Длина x Высота x Ширина\))?"
    match = re.search(pattern, description)
    if match:
        depth = float(match.group(1))
        height = float(match.group(2))
        width = float(match.group(3))
        raw_dimensions = match.group(0).strip()  # Исходная строка полностью
        # Возвращаем по логике доп.скрипта: depth, width, height, а также raw_dimensions
        return depth, width, height, raw_dimensions
    return None, None, None, None

def fetch_data_for_ids(product_ids):
    data = []
    driver = webdriver.Firefox(service=Service())  # Geckodriver должен быть найден автоматически
    wait = WebDriverWait(driver, 20)  # Увеличено время ожидания

    for product_id in product_ids:
        try:
            driver.get(f"https://shop.mango.com/us/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Прокрутка страницы для подгрузки контента
            scroll_down(driver)

            # Парсинг названия товара
            try:
                product_name_element = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1.ProductDetail_title___WrC_"))
                )
                product_name = product_name_element.text.strip()
                logging.info(f"Название товара для артикула {product_id}: {product_name}")
            except Exception as e:
                logging.warning(f"Название товара не найдено для артикула {product_id}: {e}")
                product_name = "Название не найдено"

            # Парсинг описания товара
            try:
                description_div = wait.until(
                    EC.presence_of_element_located((By.ID, "pdp-description"))
                )
                paragraphs = description_div.find_elements(By.TAG_NAME, "p")
                # Объединяем текст всех параграфов, исключая пустые строки
                description_text = ' '.join([p.text.strip() for p in paragraphs if p.text.strip()])
                logging.info(f"Описание товара для артикула {product_id}: {description_text}")
            except Exception as e:
                logging.warning(f"Описание товара не найдено для артикула {product_id}: {e}")
                description_text = "Описание не найдено"

            # Попытка раскрыть состав (если есть кнопка)
            try:
                toggle_button = driver.find_element(By.CSS_SELECTOR, "div.Element_title__W_VE0")
                toggle_button.click()
                logging.info(f"Кнопка для раскрытия состава нажата для артикула {product_id}")
                time.sleep(2)
            except Exception as e:
                logging.info(f"Кнопка для раскрытия состава не найдена для артикула {product_id}: {e}")

            # Поиск состава и страны производства
            try:
                div_element = driver.find_element(By.CSS_SELECTOR, "div.PropertiesContent_content__T7Hg5.PropertiesContent_isNotAccordion__2NP4N")

                # Попытка парсинга состава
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

                    # Если в стране есть двоеточие, убираем
                    if ":" in country_text:
                        country_text = country_text.split(":", 1)[1].strip()
                except:
                    country_text = "Страна производства не найдена"
                    
            except:
                composition_text = "Div не найден"
                country_text = "Div для страны не найден"

            # Парсим размеры по логике из дополнительного скрипта
            depth, width, height, raw_dimensions = parse_dimensions(description_text)

            data.append({
                "Артикул": product_id,
                "Название товара": product_name,
                "Описание товара": description_text,
                "Состав": composition_text,
                "Страна производства": country_text,
                "Глубина": depth,
                "Ширина": width,
                "Высота": height,
                "Габариты": raw_dimensions if raw_dimensions else None  # Исходная строка с размерами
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
    product_ids = [
        '77004033', '77007119', '77007123',
        '77005666', '77024058', '77036353', '77046000', '77047689', '77075999'
        # Добавьте остальные артикулы при необходимости
    ]

    num_threads = 8

    data = fetch_data_multithreaded(product_ids, num_threads)

    # Сохранение данных в Excel
    df = pd.DataFrame(data)
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\объединенные_данные.xlsx"
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

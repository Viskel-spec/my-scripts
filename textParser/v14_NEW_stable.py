import os
import re
import time
import logging
import requests
import pandas as pd
import concurrent.futures
import threading
from bs4 import BeautifulSoup

# ===== Selenium =====
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options

###############################################################################
# Глобальные настройки
###############################################################################

BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\img_test"
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0"
})

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Семафор для ограничения 7 потоков Selenium
SELENIUM_SEMAPHORE = threading.Semaphore(7)

def log_parse_error(message: str):
    os.makedirs(BASE_SAVE_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")

###############################################################################
# Парсинг габаритов
###############################################################################

def parse_dimensions(description: str):
    """
    Ищем "число x число x число cm (Длина x Высота x Ширина)" (опционально).
    Возвращаем (depth, width, height, raw_dimensions).
    """
    pattern = r"(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*cm(?:\s*\(Длина x Высота x Ширина\))?"
    match = re.search(pattern, description)
    if match:
        depth = float(match.group(1))
        width = float(match.group(2))
        height = float(match.group(3))
        raw_dimensions = match.group(0).strip()
        return depth, width, height, raw_dimensions
    return None, None, None, None

###############################################################################
# "Пошив:"
###############################################################################

def parse_country_only_poshiv(text: str):
    """
    Если 'Пошив: Китай\"' => 'Китай'
    Если нет 'Пошив:', => 'Страна производства не найдена'
    """
    if not text:
        return "Страна производства не найдена"
    lower = text.lower()
    if "пошив:" in lower:
        splitted = lower.split("пошив:", 1)[1]
        cleaned = splitted.replace("\\", "").replace('"', '').strip()
        return cleaned.capitalize()
    return "Страна производства не найдена"

###############################################################################
# Состав и Страна в "JSON-подобном" тексте
###############################################################################

def parse_composition_and_country(html_text: str):
    """
    1) Заменяем '\\"' на '"', чтобы корректно обработать JSON-подобные строки.
    2) Извлекаем все элементы из 'compositions' и объединяем их с сохранением ключей.
    3) Извлекаем 'assembly' или 'finish' как страну производства.
    """
    # Заменяем экранированные кавычки
    clean = html_text.replace('\\"', '"')

    composition = "Состав не найден"
    poshiv_result = "Страна производства не найдена"

    # Извлечение compositions
    comp_array = re.search(r'"compositions"\s*:\s*\[\s*(.*?)\]', clean, flags=re.DOTALL | re.IGNORECASE)
    if comp_array:
        contents = comp_array.group(1)
        strings = re.findall(r'"([^"]*)"', contents)
        compositions = []
        for s in strings:
            if ':' in s:
                compositions.append(s.strip())
        if compositions:
            # Проверяем, содержат ли компоненты ключи (например, 'Shoeupper:', 'Lining:')
            has_component_keys = any(re.match(r'^[A-Za-z]+\s*:', comp) for comp in compositions)
            if has_component_keys:
                # Если компоненты уже имеют ключи, объединяем их без добавления 'Composition: '
                composition = '. '.join(compositions) + '.'
            else:
                # Если компоненты не имеют ключей, добавляем 'Composition: ' в начало
                composition = 'Composition: ' + '. '.join(compositions) + '.'

    # Запасной вариант для compositions
    if composition == "Состав не найден":
        alt_match = re.search(r"Composition:\s*([\w\s,%]+)", clean, flags=re.IGNORECASE)
        if alt_match:
            composition = 'Composition: ' + alt_match.group(1).strip() + '.'

    # Извлечение assembly или finish из originCountries
    origin_countries_match = re.search(r'"originCountries"\s*:\s*{\s*([^}]*)}', clean, re.IGNORECASE)
    if origin_countries_match:
        origin_content = origin_countries_match.group(1)
        assembly_match = re.search(r'"assembly"\s*:\s*"([^"]+)"', origin_content, re.IGNORECASE)
        finish_match = re.search(r'"finish"\s*:\s*"([^"]+)"', origin_content, re.IGNORECASE)
        if assembly_match:
            poshiv_result = assembly_match.group(1).strip().capitalize()
        elif finish_match:
            poshiv_result = finish_match.group(1).strip().capitalize()
    else:
        # Запасной вариант для Пошив
        pmatch = re.search(r'Пошив:\s*"([^"]+)"', clean, flags=re.IGNORECASE)
        if pmatch:
            raw_poshiv = pmatch.group(1)
            poshiv_result = raw_poshiv.strip().capitalize()

    return composition, poshiv_result

###############################################################################
# 1) parse_without_selenium
###############################################################################

def parse_without_selenium(product_id: str):
    """
    Короткий URL: https://shop.mango.com/kz/ru/p/{product_id}
    1) Ищем h1 -> Название
    2) div#truncate-text -> 2 <p>: первый = описание, второй = габариты
    3) parse_composition_and_country(html_text)
    Если нет названия и описания => return None => fallback Selenium
    """
    url = f"https://shop.mango.com/kz/ru/p/{product_id}"
    logging.info(f"[{product_id}] short_url: {url}")

    try:
        resp = SESSION.get(url, timeout=15)
        resp.raise_for_status()
        html_text = resp.text

        # Сохраняем debug
        debug_path = os.path.join(BASE_SAVE_DIR, f"debug_{product_id}.html")
        with open(debug_path, "w", encoding="utf-8") as f:
            f.write(html_text)

        soup = BeautifulSoup(html_text, "html.parser")

        h1 = soup.find("h1")
        product_name = h1.get_text(strip=True) if h1 else "Название не найдено"

        description_text = "Описание не найдено"
        depth = width = height = None
        raw_dimensions = None

        trunc_div = soup.find("div", id="truncate-text")
        if trunc_div:
            p_list = trunc_div.find_all("p", recursive=False)
            if len(p_list) > 0:
                description_text = p_list[0].get_text(strip=True)
            if len(p_list) > 1:
                d, w, h_, raw_ = parse_dimensions(p_list[1].get_text(strip=True))
                if d is not None:
                    depth, width, height, raw_dimensions = d, w, h_, raw_

        if product_name == "Название не найдено" and description_text == "Описание не найдено":
            logging.info(f"[{product_id}] (requests) нет названия/описания => fallback Selenium.")
            return None

        comp_text, poshiv_val = parse_composition_and_country(html_text)

        # Если страна не найдена => debug_nocountry
        if poshiv_val == "Страна производства не найдена":
            nocountry_path = os.path.join(BASE_SAVE_DIR, f"debug_nocountry_{product_id}.html")
            with open(nocountry_path, "w", encoding="utf-8") as f:
                f.write(html_text)
            logging.info(f"[{product_id}] Страна не найдена => {nocountry_path}")

        return {
            "Артикул": product_id,
            "Название товара": product_name,
            "Описание товара": description_text,
            "Состав": comp_text,
            "Страна производства": poshiv_val,
            "Глубина": depth,
            "Ширина": width,
            "Высота": height,
            "Габариты": raw_dimensions if raw_dimensions else None
        }

    except Exception as e:
        logging.error(f"[{product_id}] short_url ошибка: {e}")
        return None

###############################################################################
# 2) parse_with_selenium
###############################################################################

def scroll_down(driver):
    scroll_pause_time = 2
    scroll_attempts = 5
    for _ in range(scroll_attempts):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)

def parse_from_html(html_text: str, old_product_id: str):
    """
    Парсим h1, описание (div#truncate-text), габариты (parse_dimensions).
    + parse_composition_and_country(…).
    Если страна не найдена -> debug_nocountry_{old_product_id}.html
    """
    soup = BeautifulSoup(html_text, "html.parser")

    h1 = soup.find("h1")
    product_name = h1.get_text(strip=True) if h1 else "Название не найдено"

    description_text = "Описание не найдено"
    depth = width = height = None
    raw_dimensions = None

    div_trunc = soup.find("div", id="truncate-text")
    if div_trunc:
        p_list = div_trunc.find_all("p", recursive=False)
        if len(p_list) > 0:
            description_text = p_list[0].get_text(strip=True)
        if len(p_list) > 1:
            d, w, h_, raw_ = parse_dimensions(p_list[1].get_text(strip=True))
            if d is not None:
                depth, width, height, raw_dimensions = d, w, h_, raw_

    comp_text, poshiv_val = parse_composition_and_country(html_text)

    if poshiv_val == "Страна производства не найдена":
        nocountry_path = os.path.join(BASE_SAVE_DIR, f"debug_nocountry_{old_product_id}.html")
        with open(nocountry_path, "w", encoding="utf-8") as f:
            f.write(html_text)

    return {
        "Артикул": old_product_id,
        "Название товара": product_name,
        "Описание товара": description_text,
        "Состав": comp_text,
        "Страна производства": poshiv_val,
        "Глубина": depth,
        "Ширина": width,
        "Высота": height,
        "Габариты": raw_dimensions if raw_dimensions else None
    }

def parse_with_selenium(old_product_id: str):
    """
    1) Открываем search?kw={old_product_id}.
    2) Ищем a[href*='/p/'], кликаем -> driver.get(...)
    3) Берём page_source -> parse_from_html(...).
    """
    search_url = f"https://shop.mango.com/kz/search?kw={old_product_id}&origin=written&brand=false&subbrand=false"
    logging.info(f"[{old_product_id}] Selenium URL: {search_url}")

    with SELENIUM_SEMAPHORE:
        driver_path = r"C:\Windows\geckodriver.exe"
        service = Service(driver_path)
        options = Options()
        # options.headless = True  # Включите, если не хотите видеть браузер

        driver = webdriver.Firefox(service=service, options=options)
        driver.implicitly_wait(10)
        try:
            driver.get(search_url)
            scroll_down(driver)

            try:
                link_el = driver.find_element(By.CSS_SELECTOR, "a[href*='/p/']")
            except:
                logging.info(f"[{old_product_id}] Selenium: не нашли <a href*='/p/'].")
                return None

            href = link_el.get_attribute("href")
            logging.info(f"[{old_product_id}] Selenium: переходим по {href}")
            driver.get(href)
            time.sleep(3)  # Ждем загрузки страницы

            html_text = driver.page_source
            data = parse_from_html(html_text, old_product_id)

            if data["Название товара"] == "Название не найдено" and data["Описание товара"] == "Описание не найдено":
                logging.info(f"[{old_product_id}] Selenium: ничего не нашли (после перехода).")
                return None
            else:
                logging.info(f"[{old_product_id}] Selenium: данные извлечены (через переход).")
                return data

        except Exception as e:
            logging.error(f"[{old_product_id}] Selenium ошибка: {e}")
            return None
        finally:
            driver.quit()

###############################################################################
# 3) Pipeline parse_one_item
###############################################################################

def parse_one_item(product_id: str):
    data = parse_without_selenium(product_id)
    if data is not None:
        return data

    data2 = parse_with_selenium(product_id)
    return data2

###############################################################################
# 4) Основная функция
###############################################################################

def main():
    product_ids = ['77016749', '77056753', '87000268', '87000282', '87000360', '87000602', '87000603', '87000605', '87000606', '87000616', '87000618', '87010212', '87010269', '87010293', '87010362', '87010610', '87010620', '87010636', '87011514', '87020252', '87020253', '87020600', '87020619', '87020634', '87030250', '87030441', '87030442', '87030576', '87030580', '87030599', '87040269', '87040352', '87040358', '87040360', '87040416', '87040422', '87040425', '87040442', '87040598', '87040603', '87042895', '87050256', '87050281', '87050352', '87050430', '87050440', '87050442', '87050445', '87050576', '87050599', '87050601', '87050610', '87050616', '87051514', '87052888', '87052895', '87060306', '87060412', '87060414', '87060430', '87060575', '87060585', '87060600', '87062895', '87070309', '87070412', '87070414', '87070424', '87070452', '87070575', '87070600', '87070616', '87070636', '87070642', '87071056', '87071513', '87072895', '87080306', '87080411', '87080413', '87080425', '87080439', '87080441', '87080444', '87080454', '87080574', '87080597', '87080602', '87080604', '87080623', '87081048', '87084073', '87090415', '87090429', '87090430', '87090432', '87090440', '87090441', '87090444', '87090452', '87090454', '87090603', '87090606', '87090613', '87090614', '87091055', '87092894', '87870600', '87900441', '87930599', '87950600', '77067929', '87000259', '87000466', '87000626', '87010449', '87010451', '87012894', '87020429', '87020454', '87020626', '87030428', '87030634', '87040361', '87040362', '87040577', '87040596', '87040653', '87050641', '87060305', '87080424', '87090329', '87090442']

    results = []
    # Многопоточность на 10 потоков
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        fut_map = {executor.submit(parse_one_item, pid): pid for pid in product_ids}
        for fut in concurrent.futures.as_completed(fut_map):
            pid = fut_map[fut]
            try:
                res = fut.result()
                if res:
                    results.append(res)
                else:
                    logging.info(f"[{pid}] Нет данных ни без Selenium, ни c Selenium.")
                    log_parse_error(f"[{pid}] Все способы не дали результата.")
            except Exception as e:
                logging.error(f"[{pid}] Ошибка в потоке: {e}")

    if results:
        df = pd.DataFrame(results, columns=[
            "Артикул",
            "Название товара",
            "Описание товара",
            "Состав",
            "Страна производства",
            "Глубина",
            "Ширина",
            "Высота",
            "Габариты",
        ])
        excel_path = os.path.join(BASE_SAVE_DIR, "объединенные_данные.xlsx")
        df.to_excel(excel_path, index=False)
        print(f"Данные сохранены в: {excel_path}")
    else:
        print("Нет данных для сохранения.")

    print("Готово!")

if __name__ == "__main__":
    main()

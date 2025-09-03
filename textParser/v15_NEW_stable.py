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

BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser"
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0"
})

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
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
    Возвращаем (depth, height, width, raw_dimensions).
    """
    pattern = r"(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*cm(?:\s*\(Длина\s*x\s*Высота\s*x\s*Ширина\))?"
    match = re.search(pattern, description)
    if match:
        depth = float(match.group(1))
        height = float(match.group(2))  # Второе число - Высота
        width = float(match.group(3))   # Третье число - Ширина
        raw_dimensions = match.group(0).strip()
        return depth, height, width, raw_dimensions
    return None, None, None, None

###############################################################################
# "Пошив:"
###############################################################################

def parse_country_only_poshiv(text: str):
    """
    Если 'Пошив: Китай' => 'Китай'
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
            has_component_keys = any(re.match(r'^[A-Za-zА-Яа-яЁё]+\s*:', comp) for comp in compositions)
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
        depth = height = width = None
        raw_dimensions = None

        trunc_div = soup.find("div", id="truncate-text")
        if trunc_div:
            p_list = trunc_div.find_all("p", recursive=False)
            if len(p_list) > 0:
                description_text = p_list[0].get_text(strip=True)
            if len(p_list) > 1:
                d, h, w, raw_ = parse_dimensions(p_list[1].get_text(strip=True))
                if d is not None:
                    depth, height, width, raw_dimensions = d, h, w, raw_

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
    depth = height = width = None
    raw_dimensions = None

    div_trunc = soup.find("div", id="truncate-text")
    if div_trunc:
        p_list = div_trunc.find_all("p", recursive=False)
        if len(p_list) > 0:
            description_text = p_list[0].get_text(strip=True)
        if len(p_list) > 1:
            d, h, w, raw_ = parse_dimensions(p_list[1].get_text(strip=True))
            if d is not None:
                depth, height, width, raw_dimensions = d, h, w, raw_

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
    product_ids = ['87094408', '87050617', '87034092', '87034780', '87034093', '87074778', '87044070', '87032540', '87073279', '87032889', '87950380', '87011047', '87014783', '87064389', '87043275', '87093651', '87014784', '87030580', '87025923', '87093274', '87074423', '87094388', '87044412', '77072537', '87004083', '87004084', '87014091', '87014092', '87024080', '87040433', '87014081', '87024073', '87004085', '87083282', '87024075', '87024078', '87090457', '87033278', '87033277', '87030427', '87074091', '87000293', '87010287', '87014075', '87024082', '87000258', '87020638', '87014079', '87020635', '87090442', '87003287', '87092890', '87002899', '87003283', '87014083', '87023281', '87033280', '87003285', '87040574', '87020454', '87020455', '87070443', '87090648', '87063279', '87063269', '87094089', '87080629', '87074078', '87024092', '87034090', '87084089', '87064079', '87054074', '87024409', '87044408', '87084778', '87073271', '87074092', '87034069', '87040432', '87084072', '87080596', '87034805', '87063290', '87034095', '87014096', '87044094', '87004813', '87010626', '87044811', '87084093', '87010379', '87071518', '87014779', '87004081', '87004072', '87084423', '87004071', '87034072', '87034091', '87004070', '87004786', '87084063', '87094776', '87094069', '87054072', '87004075', '87084092', '87004783', '87034802', '87025730', '87064792', '87094409', '87034411', '87084409', '87084412', '87064414', '87054800', '87044801', '87024802', '87024806', '87024805', '87083277', '87054812', '87034813', '87064778', '87034082', '87032890', '87024083', '87094093', '87074803', '87064406', '87050600', '87021047', '87093286', '87093289', '87050291', '87073295', '87064076', '87024068', '87084066', '87034423', '87084397', '87094079', '87024777', '87083290', '87064074', '87034078', '87084074', '87064075', '87094067', '87013657', '87023272', '87062888', '87003277', '87073270', '87013273', '87033271', '87014070', '87014415', '77067658', '87044410', '87064078', '87010434', '87094073', '87000435', '87010436', '87010437', '87044082', '87073632', '87044411', '87044406', '87004408', '87074077', '87034079', '87083294', '87034408', '87014409', '87040653', '87070455', '87970455', '87024779', '87084811', '87074069']

    results = []
    # Многопоточность на 10 потоков
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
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

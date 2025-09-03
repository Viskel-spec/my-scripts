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

# Папка, где лежат наши Excel-файлы (kaspi.xlsx и файл с "Референция")
EXCEL_FOLDER = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2025_Mango\09\kaspi"

# Папка для сохранения логов и итогового Excel
BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser"
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0"
    }
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)

# Семафор для ограничения 7 потоков Selenium
SELENIUM_SEMAPHORE = threading.Semaphore(7)


def log_parse_error(message: str):
    os.makedirs(BASE_SAVE_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")


###############################################################################
# Функции для чтения Excel (Референция)
###############################################################################


def get_references_from_excel(folder_path):
    """
    1. Ищем Excel-файл в папке folder_path (кроме kaspi.xlsx и ~$ временных).
    2. Читаем столбец 'Референция' (нечувствительно к регистру).
    3. Убираем дубли (drop_duplicates).
    4. Возвращаем список референций (str).
    """
    excel_files = [
        f
        for f in os.listdir(folder_path)
        if f.lower().endswith(".xlsx")
        and f.lower() != "kaspi.xlsx"
        and not f.startswith("~$")  # игнорируем временные файлы Excel
    ]
    if not excel_files:
        logging.info(
            f"Нет файла с референциями (кроме kaspi.xlsx) в папке: {folder_path}"
        )
        return []

    # Берём первый найденный Excel
    excel_path = os.path.join(folder_path, excel_files[0])
    logging.info(f"Используем Excel-файл: {excel_path}")

    df = pd.read_excel(excel_path)

    # Ищем столбец "Референция" (учитываем регистр)
    target_col = None
    for col in df.columns:
        if col.strip().lower() == "референция":
            target_col = col
            break

    if not target_col:
        logging.info(
            f"Не найден столбец 'Референция' (в любом регистре) в файле: {excel_files[0]}"
        )
        return []

    series = df[target_col].dropna().astype(str).str.strip().drop_duplicates()
    references = series.tolist()

    logging.info(
        f"Найдено {len(references)} уникальных референций в файле '{excel_files[0]}'"
    )
    return references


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
        height = float(match.group(2))
        width = float(match.group(3))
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
        cleaned = splitted.replace("\\", "").replace('"', "").strip()
        return cleaned.capitalize()
    return "Страна производства не найдена"


###############################################################################
# Состав и Страна в "JSON-подобном" тексте + Парсинг <ul class="OriginCountries_list__...">
###############################################################################


def parse_composition_and_country(html_text: str):
    """
    1) Заменяем '\\"' на '"', чтобы корректно обработать JSON-подобные строки.
    2) Извлекаем 'compositions' (если есть).
    3) Пытаемся найти 'assembly' или 'finish' в 'originCountries'.
    4) Смотрим <ul class="OriginCountries_list__xBfM9"> <li>Производство: XXX</li>
    5) Смотрим "children": ["Производство: XXX"] (если ещё не нашли).
    6) Глобальный поиск "Производство: ..." (пункт E).
    """
    clean = html_text.replace('\\"', '"')

    composition = "Состав не найден"
    poshiv_result = "Страна производства не найдена"

    # (A) Поиск JSON-подобных "compositions"
    comp_array = re.search(
        r'"compositions"\s*:\s*\[\s*(.*?)\]', clean, flags=re.DOTALL | re.IGNORECASE
    )
    if comp_array:
        contents = comp_array.group(1)
        strings = re.findall(r'"([^"]*)"', contents)
        compositions = []
        for s in strings:
            if ":" in s:
                compositions.append(s.strip())
        if compositions:
            has_component_keys = any(
                re.match(r"^[A-Za-zА-Яа-яЁё]+\s*:", comp) for comp in compositions
            )
            if has_component_keys:
                composition = ". ".join(compositions) + "."
            else:
                composition = "Composition: " + ". ".join(compositions) + "."

    if composition == "Состав не найден":
        alt_match = re.search(r"Composition:\s*([\w\s,%]+)", clean, flags=re.IGNORECASE)
        if alt_match:
            composition = "Composition: " + alt_match.group(1).strip() + "."

    # (B) Поиск JSON-pod 'originCountries': assembly/finish
    origin_countries_match = re.search(
        r'"originCountries"\s*:\s*{\s*([^}]*)}', clean, re.IGNORECASE
    )
    if origin_countries_match:
        origin_content = origin_countries_match.group(1)
        assembly_match = re.search(
            r'"assembly"\s*:\s*"([^"]+)"', origin_content, re.IGNORECASE
        )
        finish_match = re.search(
            r'"finish"\s*:\s*"([^"]+)"', origin_content, re.IGNORECASE
        )
        if assembly_match:
            poshiv_result = assembly_match.group(1).strip().capitalize()
        elif finish_match:
            poshiv_result = finish_match.group(1).strip().capitalize()
    else:
        # запасной вариант 'Пошив:'
        pmatch = re.search(r'Пошив:\s*"([^"]+)"', clean, flags=re.IGNORECASE)
        if pmatch:
            raw_poshiv = pmatch.group(1)
            poshiv_result = raw_poshiv.strip().capitalize()

    # (C) <ul class="OriginCountries_list__xBfM9">: <li>Производство: XXX</li>
    if poshiv_result == "Страна производства не найдена":
        soup = BeautifulSoup(html_text, "html.parser")
        origin_list = soup.select("ul.OriginCountries_list__xBfM9 li")
        for li in origin_list:
            text_li = li.get_text(strip=True)
            if text_li.lower().startswith("производство:"):
                splitted = text_li.split(":", 1)
                if len(splitted) == 2:
                    candidate = splitted[1].strip()
                    poshiv_result = candidate[0].upper() + candidate[1:].lower()
                    break

    # (D) "children": ["Производство: XXX"]
    if poshiv_result == "Страна производства не найдена":
        children_match = re.search(
            r'"children"\s*:\s*\[\s*"([^"]+)"', clean, re.IGNORECASE
        )
        if children_match:
            inside = children_match.group(1)
            if inside.lower().startswith("производство:"):
                splitted = inside.split(":", 1)
                if len(splitted) == 2:
                    candidate = splitted[1].strip()
                    poshiv_result = candidate[0].upper() + candidate[1:].lower()

    # (E) Глобальный поиск "Производство:\s*(...)" (если всё ещё не нашли)
    if poshiv_result == "Страна производства не найдена":
        match_global = re.search(r"Производство:\s*([А-Яа-яЁёA-Za-z\-\s]+)", clean)
        if match_global:
            candidate = match_global.group(1).strip()
            poshiv_result = candidate[0].upper() + candidate[1:].lower()

    return composition, poshiv_result


###############################################################################
# parse_without_selenium
###############################################################################


def parse_without_selenium(product_id: str):
    url = f"https://shop.mango.com/kz/ru/p/{product_id}"
    logging.info(f"[{product_id}] short_url: {url}")

    try:
        resp = SESSION.get(url, timeout=15)
        resp.raise_for_status()
        html_text = resp.text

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

        if (
            product_name == "Название не найдено"
            and description_text == "Описание не найдено"
        ):
            logging.info(
                f"[{product_id}] (requests) нет названия/описания => fallback Selenium."
            )
            return None

        comp_text, poshiv_val = parse_composition_and_country(html_text)

        if poshiv_val == "Страна производства не найдена":
            logging.info(f"[{product_id}] Страна не найдена в parse_without_selenium")

        return {
            "Артикул": product_id,
            "Название товара": product_name,
            "Описание товара": description_text,
            "Состав": comp_text,
            "Страна производства": poshiv_val,
            "Глубина": depth,
            "Ширина": width,
            "Высота": height,
            "Габариты": raw_dimensions if raw_dimensions else None,
        }

    except Exception as e:
        logging.error(f"[{product_id}] short_url ошибка: {e}")
        return None


###############################################################################
# parse_with_selenium
###############################################################################


def scroll_down(driver):
    scroll_pause_time = 2
    scroll_attempts = 5
    for _ in range(scroll_attempts):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)


def parse_from_html(html_text: str, old_product_id: str):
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

    return {
        "Артикул": old_product_id,
        "Название товара": product_name,
        "Описание товара": description_text,
        "Состав": comp_text,
        "Страна производства": poshiv_val,
        "Глубина": depth,
        "Ширина": width,
        "Высота": height,
        "Габариты": raw_dimensions if raw_dimensions else None,
    }


def parse_with_selenium(old_product_id: str):
    search_url = f"https://shop.mango.com/kz/search?kw={old_product_id}&origin=written&brand=false&subbrand=false"
    logging.info(f"[{old_product_id}] Selenium URL: {search_url}")

    with SELENIUM_SEMAPHORE:
        driver_path = r"C:\Windows\geckodriver.exe"
        service = Service(driver_path)
        options = Options()
        # options.headless = True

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
            time.sleep(3)

            html_text = driver.page_source

            data = parse_from_html(html_text, old_product_id)

            if (
                data["Название товара"] == "Название не найдено"
                and data["Описание товара"] == "Описание не найдено"
            ):
                logging.info(
                    f"[{old_product_id}] Selenium: ничего не нашли (после перехода)."
                )
                return None
            else:
                logging.info(
                    f"[{old_product_id}] Selenium: данные извлечены (через переход)."
                )
                return data

        except Exception as e:
            logging.error(f"[{old_product_id}] Selenium ошибка: {e}")
            return None
        finally:
            driver.quit()


###############################################################################
# parse_one_item
###############################################################################


def parse_one_item(product_id: str):
    data = parse_without_selenium(product_id)
    if data is not None:
        return data

    data2 = parse_with_selenium(product_id)
    return data2


###############################################################################
# Основная функция
###############################################################################


def main():
    # 1) Считываем референции из Excel
    product_ids = get_references_from_excel(EXCEL_FOLDER)
    if not product_ids:
        logging.info("Нет референций для обработки. Завершение скрипта.")
        return

    # 2) Обрабатываем все (или ограничьте для теста, если нужно)
    # product_ids = product_ids[:5]

    results = []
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
        df = pd.DataFrame(
            results,
            columns=[
                "Артикул",
                "Название товара",
                "Описание товара",
                "Состав",
                "Страна производства",
                "Глубина",
                "Ширина",
                "Высота",
                "Габариты",
            ],
        )
        excel_path = os.path.join(BASE_SAVE_DIR, "объединенные_данные.xlsx")
        df.to_excel(excel_path, index=False)
        print(f"Данные сохранены в: {excel_path}")
    else:
        print("Нет данных для сохранения.")

    print("\nГотово!")


if __name__ == "__main__":
    main()

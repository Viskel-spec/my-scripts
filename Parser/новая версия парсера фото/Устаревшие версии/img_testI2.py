import os
import re
import time
import threading
import requests
import concurrent.futures
from bs4 import BeautifulSoup

# ===== Selenium =====
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options

###############################################################################
# Глобальные настройки
###############################################################################

BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Documents\1.Ежедневное\2025_Mango\02\14\kaspi\img"
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0"
})

# Если хотите ограничить кол-во одновременно запущенных браузеров, раскомментируйте:
# SELENIUM_SEMAPHORE = threading.Semaphore(7)

###############################################################################
# Логирование
###############################################################################

def log_parse_error(message: str):
    os.makedirs(BASE_SAVE_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")

###############################################################################
# Скачивание картинки
###############################################################################

def download_image(task):
    """
    task = (img_url, save_dir, file_name)
    """
    img_url, save_dir, file_name = task
    try:
        resp = SESSION.get(img_url, stream=True, timeout=15)
        resp.raise_for_status()

        os.makedirs(save_dir, exist_ok=True)
        file_path = os.path.join(save_dir, file_name)

        with open(file_path, "wb") as f:
            for chunk in resp.iter_content(8192):
                f.write(chunk)
        print(f"Скачано: {file_path}")

    except Exception as e:
        print(f"Ошибка при скачивании {img_url}: {e}")

###############################################################################
# 1) Логика без Selenium (короткий URL + fallback)
###############################################################################

def parse_without_selenium(product_id_with_color):
    """
    1) Короткий URL -> пытаемся парсить.
    2) Если не сработало, fallback_search_requests.
    Возвращает список (img_url, save_dir, file_name) или пустой список.
    """
    product_id, color_code = product_id_with_color.split("-")
    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    # Короткий URL
    short_url = f"https://shop.mango.com/us/en/p/{product_id}?c={color_code}"
    try:
        resp = SESSION.get(short_url, timeout=15)
        resp.raise_for_status()
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, "html.parser")
        images = soup.select("img.ImageGrid_image__rNegV")
        if images:
            tasks = []
            for i, im in enumerate(images):
                src = im.get("src")
                if src and src.startswith('http'):
                    fname = f"{product_id_with_color}_{i}.jpg"
                    tasks.append((src, save_dir, fname))
            print(f"[{product_id_with_color}] Короткий URL: {len(tasks)} картинок")
            return tasks
        else:
            print(f"[{product_id_with_color}] Короткий URL: 200 OK, но нет картинок")
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code
        if code not in (404, 500):
            log_parse_error(f"[{product_id_with_color}] Короткий URL: {e}")
            return []
        # Если 404/500 -> fallback
    except Exception as e:
        log_parse_error(f"[{product_id_with_color}] Короткий URL ошибка: {e}")
        return []

    # Если дошли сюда, пробуем fallback_search_requests
    tasks2 = fallback_search_requests(product_id_with_color)
    return tasks2

def fallback_search_requests(product_id_with_color):
    """
    Идём на https://shop.mango.com/us/en/search?kw={product_id},
    ищем <a href="/p/...">, подставляем цвет, проверяем наличие картинок.
    Возвращает список tasks или []
    """
    product_id, color_code = product_id_with_color.split("-")
    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    search_url = f"https://shop.mango.com/us/en/search?kw={product_id}"
    try:
        r = SESSION.get(search_url, timeout=15)
        r.raise_for_status()
    except Exception as e:
        msg = f"[{product_id_with_color}] fallback_search: {search_url} ошибка: {e}"
        log_parse_error(msg)
        print(msg)
        return []

    soup = BeautifulSoup(r.text, "html.parser")
    link = soup.select_one("a[href*='/p/']")
    if not link:
        msg = f"[{product_id_with_color}] fallback_search: нет ссылок /p/ в поиске"
        log_parse_error(msg)
        print(msg)
        return []

    relative = link.get("href")
    if not relative:
        msg = f"[{product_id_with_color}] fallback_search: пустой href"
        log_parse_error(msg)
        print(msg)
        return []

    final_url = "https://shop.mango.com" + relative
    import re
    if "?c=" in final_url:
        final_url = re.sub(r"\?c=[^&]+", f"?c={color_code}", final_url)
    else:
        if "?" in final_url:
            final_url += f"&c={color_code}"
        else:
            final_url += f"?c={color_code}"

    # Теперь грузим final_url
    try:
        r2 = SESSION.get(final_url, timeout=15)
        r2.raise_for_status()
        soup2 = BeautifulSoup(r2.text, "html.parser")
        imgs2 = soup2.select("img.ImageGrid_image__rNegV")
        if not imgs2:
            msg = f"[{product_id_with_color}] fallback_search: нет картинок"
            print(msg)
            return []
        tasks2 = []
        for i, im in enumerate(imgs2):
            src = im.get("src")
            if src and src.startswith('http'):
                fname = f"{product_id_with_color}_{i}.jpg"
                tasks2.append((src, save_dir, fname))
        print(f"[{product_id_with_color}] fallback_search: {len(tasks2)} картинок")
        return tasks2
    except Exception as e:
        msg = f"[{product_id_with_color}] fallback_search final_url ошибка: {e}"
        log_parse_error(msg)
        print(msg)
        return []

###############################################################################
# 2) Selenium
###############################################################################

def parse_with_selenium(product_id_with_color):
    """
    Логика вашего "старого" скрипта, только с конкретным путем к geckodriver.exe.
    """
    product_id, color_code = product_id_with_color.split("-")
    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    # Используем kz-домен, как в "старом" скрипте
    search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"

    tasks = []
    # Если хотите ограничить кол-во одновременно запущенных браузеров, 
    # раскомментируйте:
    # with SELENIUM_SEMAPHORE:
    driver_path = r"C:/Windows/geckodriver.exe"  # <-- Укажите свой путь
    service = Service(driver_path)

    options = Options()
    options.headless = True

    driver = webdriver.Firefox(service=service, options=options)
    try:
        print(f"[{product_id_with_color}] Selenium: открываем {search_url}")
        driver.get(search_url)
        time.sleep(7)

        current_url = driver.current_url
        if f"{product_id}?c={color_code}" not in current_url:
            print(f"[{product_id_with_color}] обновляем цвет => {color_code}")
            correct_url = current_url.split('?')[0] + f"?c={color_code}"
            driver.get(correct_url)
            time.sleep(7)

        images = driver.find_elements(By.CSS_SELECTOR, 'img.ImageGrid_image__rNegV')
        print(f"[{product_id_with_color}] Selenium: нашёл {len(images)} изображений")
        for i, elem in enumerate(images):
            src = elem.get_attribute("src")
            if src and src.startswith('http'):
                fname = f"{product_id_with_color}_{i}.jpg"
                tasks.append((src, save_dir, fname))
    except Exception as e:
        print(f"[{product_id_with_color}] Selenium ошибка: {e}")
    finally:
        driver.quit()

    return tasks

###############################################################################
# 3) Pipeline: parse_one_item
###############################################################################

def parse_one_item(product_id_with_color):
    """
    1) Пробуем parse_without_selenium
    2) Если нет результатов => parse_with_selenium
    """
    tasks = parse_without_selenium(product_id_with_color)
    if tasks:
        return tasks
    else:
        tasks_selen = parse_with_selenium(product_id_with_color)
        return tasks_selen

###############################################################################
# Основная функция: как только получили ссылки - сразу качаем
###############################################################################

def main():
    product_ids_with_colors = ['87094408-08', '87032889-56', '87043275-37']

    # Пул на 10 потоков для парсинга
    parse_pool = concurrent.futures.ThreadPoolExecutor(max_workers=50)
    # Пул на 10 потоков для скачивания
    download_pool = concurrent.futures.ThreadPoolExecutor(max_workers=50)

    parse_futures = []
    for art_col in product_ids_with_colors:
        # Запускаем parse_one_item (в 10 потоках)
        fut = parse_pool.submit(parse_one_item, art_col)
        parse_futures.append((art_col, fut))

    # as_completed => как только парсинг готов – сразу качаем
    for (art_col, future) in parse_futures:
        tasks = future.result()  # список [(img_url, save_dir, fname), ...]
        if tasks:
            print(f"[{art_col}] Всего картинок: {len(tasks)}. Начинаю скачивание...")
            for t in tasks:
                download_pool.submit(download_image, t)
        else:
            print(f"[{art_col}] Нет картинок (даже после Selenium).")
            log_parse_error(f"[{art_col}] Все способы не дали результата.")

    parse_pool.shutdown(wait=True)
    download_pool.shutdown(wait=True)

    print("\nГотово!")

if __name__ == "__main__":
    main()

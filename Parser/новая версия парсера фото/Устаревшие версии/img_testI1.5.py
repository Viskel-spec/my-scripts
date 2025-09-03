import os
import re
import time
import requests
import concurrent.futures
from bs4 import BeautifulSoup

# ==== Selenium ====
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager

###############################################################################
# Глобальные настройки
###############################################################################

BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\img_test"
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0"
})

###############################################################################
# Логирование
###############################################################################

def log_parse_error(message: str):
    os.makedirs(BASE_SAVE_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")

###############################################################################
# Функция скачивания картинки
###############################################################################

def download_image(task):
    """
    task = (img_url, save_dir, file_name).
    """
    image_url, save_dir, image_name = task
    try:
        resp = SESSION.get(image_url, stream=True, timeout=15)
        resp.raise_for_status()

        os.makedirs(save_dir, exist_ok=True)
        file_path = os.path.join(save_dir, image_name)

        with open(file_path, "wb") as f:
            for chunk in resp.iter_content(8192):
                f.write(chunk)
        print(f"Скачано: {file_path}")

    except Exception as e:
        print(f"Ошибка при скачивании {image_url}: {e}")

###############################################################################
# Способ 1: Короткий URL + fallback-поиск (requests)
###############################################################################

def parse_without_selenium(product_id_with_color):
    """
    Возвращает список (img_url, save_dir, file_name), если нашли картинки
    или []/None, если не нашли.
    
    Пытается:
    1) Короткий URL (requests)
    2) Если 404/500 или нет картинок -> fallback_search (requests)
    """
    product_id, color_code = product_id_with_color.split("-")
    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    short_url = f"https://shop.mango.com/us/en/p/{product_id}?c={color_code}"

    # Шаг 1: короткий URL
    try:
        resp = SESSION.get(short_url, timeout=15)
        resp.raise_for_status()  # 4xx/5xx => Exception
        soup = BeautifulSoup(resp.text, "html.parser")
        images = soup.select("img.ImageGrid_image__rNegV")
        if images:
            tasks = []
            for i, im in enumerate(images):
                src = im.get("src")
                if src and src.startswith("http"):
                    fname = f"{product_id_with_color}_{i}.jpg"
                    tasks.append((src, save_dir, fname))
            print(f"[{product_id_with_color}] Короткий URL: {len(tasks)} картинок")
            return tasks
        else:
            print(f"[{product_id_with_color}] Короткий URL OK, но нет картинок.")
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code
        if code not in (404, 500):
            # Логируем, если иная ошибка
            log_parse_error(f"[{product_id_with_color}] Короткий URL: {e}")
            return []
        # Если 404/500 - продолжаем
    except Exception as e:
        log_parse_error(f"[{product_id_with_color}] Короткий URL ошибка: {e}")
        return []

    # Шаг 2: fallback_search
    out = fallback_search(product_id, color_code, product_id_with_color)
    resp2, alt_err = out if isinstance(out, tuple) else (None, None)

    if resp2 is None:
        # Значит, вернулся None и причина alt_err
        log_parse_error(alt_err)
        print(f"[{product_id_with_color}] fallback_search: {alt_err}")
        return []

    # resp2 есть
    soup2 = BeautifulSoup(resp2.text, "html.parser")
    images2 = soup2.select("img.ImageGrid_image__rNegV")
    if images2:
        tasks2 = []
        for i, im in enumerate(images2):
            src = im.get("src")
            if src and src.startswith("http"):
                fname = f"{product_id_with_color}_{i}.jpg"
                tasks2.append((src, save_dir, fname))
        print(f"[{product_id_with_color}] fallback_search: {len(tasks2)} картинок")
        return tasks2
    else:
        print(f"[{product_id_with_color}] fallback_search: нет картинок.")
        return []

def fallback_search(pid, color, original_id):
    """
    Возвращает (resp, None) если нашли. Или (None, reason).
    """
    search_url = f"https://shop.mango.com/us/en/search?kw={pid}"
    try:
        r = SESSION.get(search_url, timeout=15)
        r.raise_for_status()
    except Exception as e:
        return (None, f"[{original_id}] Поиск {search_url} не открылся: {e}")

    soup = BeautifulSoup(r.text, "html.parser")
    candidate_link = soup.select_one("a[href*='/p/']")
    if not candidate_link:
        return (None, f"[{original_id}] Нет ссылки в результатах поиска")

    rel = candidate_link.get("href")
    if not rel:
        return (None, f"[{original_id}] Пустой href")

    final_url = "https://shop.mango.com" + rel
    if "?c=" in final_url:
        final_url = re.sub(r"\?c=[^&]+", f"?c={color}", final_url)
    else:
        if "?" in final_url:
            final_url += f"&c={color}"
        else:
            final_url += f"?c={color}"

    try:
        r2 = SESSION.get(final_url, timeout=15)
        r2.raise_for_status()
    except Exception as e:
        return (None, f"[{original_id}] fallback_search URL {final_url} ошибка: {e}")

    return (r2, None)


###############################################################################
# Способ 2: Selenium (headless), как в старом скрипте
###############################################################################

def parse_with_selenium(product_id_with_color):
    """
    1) Открываем https://shop.mango.com/kz/search?kw={product_id}&origin=written&...
    2) Ждём 7 сек
    3) Проверяем цвет, если не совпадает -> переходим, снова ждём
    4) Ищем img.ImageGrid_image__rNegV
    5) Возвращаем tasks (img_url, save_dir, file_name)
    """
    product_id, color_code = product_id_with_color.split("-")
    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    search_url = f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false"

    options = Options()
    options.headless = True
    service = Service(GeckoDriverManager().install())
    driver = webdriver.Firefox(service=service, options=options)

    tasks = []
    try:
        print(f"[{product_id_with_color}] Selenium открывает: {search_url}")
        driver.get(search_url)
        time.sleep(7)

        current_url = driver.current_url
        if f"{product_id}?c={color_code}" not in current_url:
            print(f"[{product_id_with_color}] Неправильный цвет в URL. Обновляем...")
            correct_url = current_url.split('?')[0] + f"?c={color_code}"
            driver.get(correct_url)
            time.sleep(7)

        images = driver.find_elements(By.CSS_SELECTOR, 'img.ImageGrid_image__rNegV')
        print(f"[{product_id_with_color}] Selenium нашёл {len(images)} изображений")

        for i, img_elem in enumerate(images):
            src = img_elem.get_attribute('src')
            if src and src.startswith('http'):
                fname = f"{product_id_with_color}_{i}.jpg"
                tasks.append((src, save_dir, fname))

    except Exception as e:
        print(f"[{product_id_with_color}] Selenium ошибка: {e}")
    finally:
        driver.quit()

    return tasks


###############################################################################
# Основная логика
###############################################################################

def parse_artikel(product_id_with_color):
    """
    1) Пытаемся parse_without_selenium
       - если вернули список != [], значит ОК
       - если вернули [] => нужно в selenium
    2) Возвращаем tuple: (product_id_with_color, tasks_list)
       - если tasks_list пуст => selenium потом
       - если tasks_list есть => всё готово
    """
    tasks = parse_without_selenium(product_id_with_color)
    if tasks:
        return (product_id_with_color, tasks)
    else:
        # Говорим, что нужно selenium
        return (product_id_with_color, None)

def parse_artikel_selenium(product_id_with_color):
    """
    Запускаем parse_with_selenium
    """
    tasks = parse_with_selenium(product_id_with_color)
    return (product_id_with_color, tasks)


def main():
    product_ids_with_colors = [
        "87190449-99",
        "87950231-32",
        "77914025-TO",
        "87050614-57",
        "87010286-99",
        # ... добавляйте свои
    ]

    # 1) Сначала параллельно обрабатываем "без Selenium"
    results_no_selenium = []
    need_selenium = []

    # Создадим pool, скажем, 10 потоков
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futs = []
        for pid_color in product_ids_with_colors:
            fut = pool.submit(parse_artikel, pid_color)
            futs.append(fut)

        for f in concurrent.futures.as_completed(futs):
            art, tasks = f.result()  # (product_id_with_color, list or None)
            if tasks is None or len(tasks) == 0:
                # Нет результатов => нужно Selenium
                need_selenium.append(art)
            else:
                # Успех
                results_no_selenium.append((art, tasks))

    # 2) Теперь параллельно обрабатываем "need_selenium" (до 7 потоков)
    results_selenium = []
    if need_selenium:
        print(f"\nЗапускаем Selenium для {len(need_selenium)} артикулов (макс 7 потоков)\n")
        with concurrent.futures.ThreadPoolExecutor(max_workers=7) as sel_pool:
            sel_futs = []
            for art in need_selenium:
                sel_futs.append(sel_pool.submit(parse_artikel_selenium, art))

            for sf in concurrent.futures.as_completed(sel_futs):
                art, tasks = sf.result()  # (product_id_with_color, list of tasks)
                if tasks:
                    results_selenium.append((art, tasks))

    # 3) Объединим результаты
    all_results = []
    all_results.extend(results_no_selenium)
    all_results.extend(results_selenium)

    # 4) Скачаем всё (параллельно, скажем, 10 потоков)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as dl_pool:
        for (art, tasks) in all_results:
            for t in tasks:
                dl_pool.submit(download_image, t)

    print("\nГотово!")


if __name__ == "__main__":
    main()

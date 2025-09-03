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

BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\img_test"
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
    product_ids_with_colors = ['77007119-32', '77007119-05', '77007123-05', '77007124-95', '77007693-96', '77009033-99', '77009042-99', '77009043-91', '77009044-99', '77009081-99', '77009082-99', '77009083-99', '77009088-01', '77009089-52', '77017922-98', 
'77018269-99', '77019033-99', '77019062-09', '77019064-78', '77019071-99', '77019072-95', '77019079-99', '77019230-57', '77019231-92', '77026003-09', '77026003-99', '77028269-05', '77028278-05', '77029057-92', '77029071-07', '77029072-43', '77029075-99', '77029076-06', '77037685-99', '77039033-78', '77039034-90', '77039037-78', '77039037-99', '77039047-37', '77039062-92', '77039063-99', '77039228-56', '77044062-99', '77046351-92', '77047126-99', '77047687-99', '77049060-99', '77049062-77', '77049062-99', '77049069-99', '77049072-01', '77057113-09', '77057661-92', '77057662-95', '77057672-32', '77057674-99', '77057682-05', '77057692-30', '77059059-99', '77059061-92', '77059062-99', '77065654-77', '77065654-99', '77065664-99', '77067125-30', '77067125-99', '77067658-50', '77067677-92', '77067692-08', '77069061-77', '77069061-99', '77069070-99', '77075664-99', '77077118-99', '77077123-99', '77077656-05', '77077657-30', '77077673-99', '77077679-92', '77077692-08', '77077917-02', '77078276-95', '77079064-78', '77079227-32', '77079227-56', '77079228-56', '77079406-08', '77087662-05', '77087692-08', '77087692-30', '77087718-56', '77089059-05', '77089069-99', '77089074-52', '77089075-43', '77089241-52', '77089244-30', '77097124-99', '77097919-08', '77098265-78', '77098265-99', '77099062-99', '77099406-37', '87000253-02', '87000268-07', '87000279-99', '87000351-02', '87000360-52', '87000370-07', '87000590-99', '87000595-35', '87000602-43', '87000602-92', '87000602-99', '87000602-56', '87000602-35', '87000606-01', '87000611-08', '87000611-37', '87000611-56', '87000616-08', '87000616-39', '87000616-99', '87000616-56', '87000618-56', '87000642-99', '87010233-99', '87010239-07', '87010278-02', '87010278-70', '87010278-99', '87010288-32', '87010290-05', '87010290-32', '87010290-37', '87010300-99', '87010302-99', '87010304-70', '87010304-99', '87010430-99', '87010431-01', '87010432-77', '87010438-07', '87010439-08', '87010576-35', '87010577-56', '87010580-31', '87010580-56', '87010581-32', '87010583-32', '87010584-35', '87010588-56', '87010596-96', '87010597-56', '87010601-02', '87010601-54', '87010622-99', '87010631-99', '87010641-96', '87011047-99', '87011514-99', '87011515-30', '87020252-08', '87020252-56', '87020252-30', '87020252-99', '87020395-99', '87020431-35', '87020431-56', '87020436-43', '87020444-95', '87020445-37', '87020575-56', '87020576-37', '87020578-95', '87020579-09', '87020581-35', '87020584-56', '87020584-92', '87020584-98', '87020600-07', '87020600-36', '87020600-54', '87020600-56', '87020613-01', '87020639-91', '87020640-08', '87020642-01', '87020642-99', '87020648-02', '87021047-99', '87022539-05', '87030432-78', '87030432-99', '87030443-30', '87030444-30', '87030449-99', '87030576-35', '87030576-56', '87030576-92', '87030580-92', '87030581-98', '87030597-70', '87030599-01', '87030599-31', '87030599-43', '87030599-56', '87030599-99', '87030600-56', '87030621-30', '87030629-99', '87030631-92', '87030632-52', '87030638-05', '87030652-30', '87032890-50', '87040264-37', '87040264-56', '87040264-73', '87040295-08', '87040295-94', '87040298-37', '87040352-05', '87040352-99', '87040352-37', '87040357-92', '87040364-78', '87040364-99', '87040383-99', '87040384-99', '87040385-01', '87040385-99', '87040421-58', '87040422-58', '87040423-99', '87040433-53', '87040433-70', '87040441-30', '87040453-70', '87040456-30', '87040457-99', 
'87040578-99', '87040598-01', '87040598-08', '87040598-78', '87040600-45', '87040616-56', '87040616-78', '87040635-02', '87040652-32', '87050231-99', '87050247-99', '87050281-99', '87050297-99', '87050350-05', '87050351-91', '87050351-94', '87050352-59', '87050417-37', '87050425-99', '87050433-43', '87050599-42', '87050599-56', '87050600-05', '87050600-56', '87050614-57', '87050625-99', '87050651-99', '87050655-78', '87060424-56', '87060428-70', '87060431-99', '87060433-01', '87060454-78', '87060456-30', '87060599-50', '87060599-52', '87060600-01', '87060600-56', '87060600-78', '87060609-70', '87060622-02', '87060622-56', '87060624-99', '87060637-07', '87060639-08', '87060652-30', '87070309-09', '87070412-32', '87070413-09', '87070433-99', '87070439-30', '87070443-99', '87070444-99', '87070451-09', '87070451-99', '87070455-99', '87070455-32', '87070593-05', '87070598-98', '87070600-43', '87070600-56', '87070614-56', '87070624-99', '87070625-30', '87070633-02', '87070633-77', '87070633-99', '87070639-05', '87070639-07', '87070652-35', '87073632-03', '87073632-56', '87080412-99', '87080414-32', '87080425-99', '87080425-37', '87080432-37', '87080444-99', '87080447-99', '87080453-05', '87080573-56', '87080575-99', '87080597-43', '87080597-78', '87080610-99', '87080613-56', '87080614-56', '87080614-78', '87080615-59', '87080628-99', '87080639-37', '87082538-05', '87082538-56', '87084073-30', '87090415-99', '87090421-08', '87090421-30', '87090430-05', '87090432-68', '87090432-96', '87090435-43', '87090450-05', '87090450-56', '87090451-05', '87090574-56', '87090574-76', '87090592-56', '87090609-30', '87090624-99', '87090654-30', '87091057-30', '87190449-99', '87810233-32', '87820582-35', '87870600-94', '87910431-01', '87910432-77', '87910438-99', '87910439-99', '87920579-94', '87920582-56', '87930441-32', '87930599-94', '87940578-32', '87940598-94', '87950231-32', '87954005-01', '87954005-43', '87954005-56', '87954005-97', '87954005-99', '87980575-32', '87990432-32', '77004034-TO', '77009085-PL', '77019057-TG', '77019072-OR', '77029078-TS', '77039071-PL', '77044056-TM', '77046355-TM', '77054026-PL', '77059055-PL', '77067937-TN', '77089054-PL', '77099059-PL', '77099069-PL', '77914025-TO', '87000223-TN', '87000258-TO', '87000259-TN', '87000288-TM', '87000293-TM', '87000355-PL', '87000599-TM', '87010236-TO', '87010243-TN', '87010286-TO', '87010287-TS', '87010302-PL', '87020383-PL', '87020436-OR', '87020449-TM', '87020450-TN', '87020451-TU', '87020456-TS', '87020637-TN', '87030426-TN', '87030427-TS', '87030636-TO', '87040382-PL', '87040388-PL', '87040448-TO', '87050297-PL', '87050433-OR', '87050646-TA', '87050650-TS', '87060305-OR', '87060305-PL', '87060437-OR', '87060576-OR', '87070441-OR', '87080596-TM', '87083275-TM', '87090436-OR', '87090436-PL']

    # Пул на 10 потоков для парсинга
    parse_pool = concurrent.futures.ThreadPoolExecutor(max_workers=10)
    # Пул на 10 потоков для скачивания
    download_pool = concurrent.futures.ThreadPoolExecutor(max_workers=10)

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

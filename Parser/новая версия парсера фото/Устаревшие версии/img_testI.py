import os
import requests
import concurrent.futures
from bs4 import BeautifulSoup

###############################################################################
# Настройки путей и глобальные объекты
###############################################################################

# Папка, куда складываем картинки
BASE_SAVE_DIR = r"C:\Users\DIAS.MURATOV\Desktop\img_test"

# Лог-файл (только ошибки парсинга) создадим **внутри** BASE_SAVE_DIR
LOG_FILE = os.path.join(BASE_SAVE_DIR, "mango_parse_errors.log")

# Глобальная сессия (keep-alive)
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) "
        "Gecko/20100101 Firefox/91.0"
    )
})

###############################################################################
# Логирование только ошибок парсинга
###############################################################################

def log_parse_error(message: str):
    """
    Записывает сообщение об ошибке парсинга в LOG_FILE.
    """
    # Создадим папку, если не существует
    os.makedirs(BASE_SAVE_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")

###############################################################################
# Функция скачивания одного изображения
###############################################################################

def download_image(task):
    """
    Получает кортеж (image_url, save_dir, image_name).
    Скачивает картинку потоково и сохраняет в указанный файл.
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
        # Ошибки скачивания выводим в консоль. (По условию логируем только ошибки парсинга)
        print(f"Ошибка при скачивании {image_url}: {e}")


###############################################################################
# Функция fallback: если короткая ссылка вернула 404/500, идём в поиск
###############################################################################

def fallback_search(product_id, color_code):
    """
    Пытается найти товар по поиску:
      1) https://shop.mango.com/us/en/search?kw={product_id}
      2) Парсит результаты, ищет ссылку содержащую /p/{product_id}
    Если найдёт -> формирует финальный URL (добавляя ?c={color_code}), возвращает (url, None) если успех,
    если не найдёт -> возвращает (None, ошибка).
    """
    search_url = f"https://shop.mango.com/us/en/search?kw={product_id}"
    try:
        r = SESSION.get(search_url, timeout=15)
        r.raise_for_status()
    except Exception as e:
        # Если и поиск упал, шансов нет
        return (None, f"Не удалось открыть поиск {search_url}: {e}")

    soup = BeautifulSoup(r.text, "html.parser")

    # Пример селектора (нужно смотреть реальный HTML результатов поиска на Mango).
    # Допустим, ссылки выглядят как <a href="/us/en/p/xxxxx?c=yy" ...>
    # Ищем href, где встречается "/p/{product_id}"
    candidate_link = soup.select_one(f"a[href*='/p/{product_id}']")
    if not candidate_link:
        return (None, f"Товар {product_id} не найден в результатах поиска.")

    # Получаем относительную ссылку
    relative_href = candidate_link.get("href")
    if not relative_href:
        return (None, f"Ссылка на товар {product_id} пустая.")

    # Формируем абсолютный URL
    base = "https://shop.mango.com"
    product_url = base + relative_href  # /us/en/p/xxxxx?c=xx

    # Нужно проверить/заменить цвет ?c=...
    # Если URL уже содержит ?c=... , заменим его на color_code
    # Иначе добавим ?c=color_code
    if "?c=" in product_url:
        import re
        product_url = re.sub(r"\?c=[^&]+", f"?c={color_code}", product_url)
    else:
        # append ?c=...
        if "?" in product_url:
            product_url += f"&c={color_code}"
        else:
            product_url += f"?c={color_code}"

    # Теперь product_url -> конечная SEO-ссылка, напр. "https://shop.mango.com/us/en/p/women/..."
    return (product_url, None)


###############################################################################
# Функция парсинга одного товара
###############################################################################

def parse_and_collect_image_urls(product_id_with_color):
    """
    1) Разбивает '87050614-57' -> ('87050614', '57').
    2) Пытается открыть короткий URL: https://shop.mango.com/us/en/p/87050614?c=57
    3) Если 404/500 -> fallback_search(product_id, color_code).
    4) Парсим HTML, ищем <img class="ImageGrid_image__rNegV">.
    5) Возвращает список (image_url, save_dir, image_name).
    """
    product_id, color_code = product_id_with_color.split("-")

    # Короткий URL
    short_url = f"https://shop.mango.com/us/en/p/{product_id}?c={color_code}"

    save_dir = os.path.join(BASE_SAVE_DIR, product_id_with_color)

    # 1) Пытаемся короткую ссылку
    final_url = short_url  # допустим, сработает
    try:
        resp = SESSION.get(final_url, timeout=15)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code
        if status_code in (404, 500):
            # Делаем fallback
            alt_url, err_msg = fallback_search(product_id, color_code)
            if alt_url is None:
                # fallback не помог -> логируем ошибку
                log_parse_error(f"[{product_id_with_color}] Невозможно найти товар. {err_msg}")
                return []
            else:
                # повезло, у нас есть альтернативный URL
                try:
                    resp = SESSION.get(alt_url, timeout=15)
                    resp.raise_for_status()
                    final_url = alt_url
                except Exception as e2:
                    # Даже при fallback URL не открывается
                    log_parse_error(f"[{product_id_with_color}] Fallback URL {alt_url} ошибка: {e2}")
                    return []
        else:
            # Если ошибка другая (403, 429, etc.), тоже логируем
            log_parse_error(f"[{product_id_with_color}] Не удалось загрузить {final_url}: {e}")
            return []
    except Exception as e:
        # Что-то другое (timeout и т.п.)
        log_parse_error(f"[{product_id_with_color}] Не удалось загрузить {final_url}: {e}")
        return []

    # Если дошли сюда, resp есть, status_code=200
    soup = BeautifulSoup(resp.text, "html.parser")
    images = soup.select("img.ImageGrid_image__rNegV")
    if not images:
        print(f"Нет картинок по селектору 'img.ImageGrid_image__rNegV' на {final_url}")
        return []

    print(f"Найдено {len(images)} картинок для {product_id_with_color} -> {final_url}")

    tasks = []
    for i, img in enumerate(images):
        img_url = img.get("src")
        if not img_url or not img_url.startswith("http"):
            continue
        image_name = f"{product_id_with_color}_{i}.jpg"
        tasks.append((img_url, save_dir, image_name))

    return tasks

###############################################################################
# Основной код (Схема B: парсим и скачиваем параллельно)
###############################################################################

def main():
    product_ids_with_colors = [
        "87190449-99",
        "87950231-32",  # Пример, который выдаёт 404
        "77914025-TO",  # Тоже 404
        # И т.д., всего 427+...
    ]

    # Создадим два пула: на 10 потоков для парсинга, 10 — для скачивания
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as parse_pool, \
         concurrent.futures.ThreadPoolExecutor(max_workers=10) as download_pool:

        # Запускаем parse_and_collect_image_urls для каждого товара
        parse_futures = [
            parse_pool.submit(parse_and_collect_image_urls, item)
            for item in product_ids_with_colors
        ]

        # По мере готовности результатов парсинга — сразу кидаем на скачивание
        for pf in concurrent.futures.as_completed(parse_futures):
            tasks_for_download = pf.result()  # список (img_url, save_dir, image_name)
            for task in tasks_for_download:
                download_pool.submit(download_image, task)

    print("\nВсе задания (парсинг + скачивание) завершены!")

if __name__ == "__main__":
    main()
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd

def fetch_data(product_ids):
    # Создаем пустой список для данных
    data = []

    # Создаем экземпляр драйвера
    driver = webdriver.Chrome()

    # Устанавливаем явные ожидания с таймаутом в 10 секунд
    wait = WebDriverWait(driver, 10)

    for product_id in product_ids:
        try:
            # Загружаем страницу товара
            driver.get(f"https://shop.mango.com/kz/search?kw={product_id}&origin=written&brand=false&subbrand=false")

            # Ждем, пока элемент с описанием не станет видимым
            description_element = wait.until(EC.visibility_of_element_located((By.XPATH, "//*[@id='productDesktop']/main/div/div[3]/div[1]/div[2]/div/p[1]")))
            
            # Ждем, пока элемент с страной производства не станет видимым
            country_element = wait.until(EC.visibility_of_element_located((By.XPATH, "//*[@id='productDesktop']/main/div/div[3]/div[1]/div[2]/div/div[2]/p[1]")))

            # Извлекаем текст из элементов
            description = description_element.text.strip()
            country = country_element.text.strip()
            
            # Добавляем данные в список
            data.append({"Артикул": product_id, "Описание": description, "Страна производства": country})

        except Exception as e:
            print(f"Не удалось загрузить данные для артикула {product_id}: {e}")

    # Закрываем драйвер после использования
    driver.quit()

    return data

def main():
    # Ваш список артикулов
    product_ids = ['67008647', '67098637', '67089227', '67039038', '77090352', '77020362', '77090327', '77010361', '77050283']
    # Получаем данные
    data = fetch_data(product_ids)

    # Создаем DataFrame из данных
    df = pd.DataFrame(data)

    # Путь для сохранения файла Excel
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\textParser\extracted_data3.xlsx"

    # Сохраняем данные в Excel
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

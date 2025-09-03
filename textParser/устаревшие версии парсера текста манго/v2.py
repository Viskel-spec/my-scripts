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

    # Закрываем драйвер после использования
    driver.quit()

    return data

def main():
    # Ваш список артикулов
    product_ids = ['67017708', '67047138', '67007117', '67048636', '67087134', '67037121', '67037122', '67067132', '67077110', '67026329', '67067710', '67087908', '67047135', '67087126', '67007148', '67027136', '67087121', '67087122', '67088657', '67097131', '67008649', '67018641', '67027123', '67048644', '67098638', '67017131', '67038650', '67097122', '67098657', '67087124', '67017707', '67017709', '67037704', '67056728', '67039037', '67047132', '67059232', '67079054', '67087133', '67006330', '67067701', '67089219', '67037702', '67047702', '67056729', '67088637', '67075747', '67097120', '67097121', '67008643', '67008648', '67076314', '67028662', '67078657', '67017128', '67028657', '67057130', '67067129', '67017127', '67048641', '67018647', '67067123', '67017133', '67027132', '67037129', '67047112', '67077117', '67097129', '67017130', '67027120', '67027930', '67017121', '67007133', '67007136', '67067136', '67057142', '67078654', '67096345', '67077136', '67097141', '67056332', '67056741', '67066741', '67087136', '67009241', '67067135', '67036314', '67068266', '67037136', '67077692', '67028651', '67038656', '67057135', '67957135', '67050644', '67057704', '67028644', '67067929']
    # Получаем данные
    data = fetch_data(product_ids)

    # Создаем DataFrame из данных
    df = pd.DataFrame(data)

    # Путь для сохранения файла Excel
    excel_path = r"C:\Users\DIAS.MURATOV\Desktop\скрипты\Parser\extracted_data4.xlsx"

    # Сохраняем данные в Excel
    df.to_excel(excel_path, index=False)

    print(f"Данные сохранены в файл: {excel_path}")

if __name__ == "__main__":
    main()

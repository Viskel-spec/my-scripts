import os

# Путь к папке с фотографиями
folder_path = r"C:\Users\DIAS.MURATOV\Downloads\FF"

# Получаем список файлов в папке
file_list = os.listdir(folder_path)

# Перебираем каждый файл
for filename in file_list:
    # Если в названии файла есть "_D1.jpg", переименовываем его в "3.jpg"
    if "_R.jpg" in filename:
        new_filename = os.path.join(folder_path, "2.jpg")
        # Если файл с таким именем уже существует, пропускаем его
        if not os.path.exists(new_filename):
            os.rename(os.path.join(folder_path, filename), new_filename)
            print(f"Файл {filename} переименован в 2.jpg")
    # Если в названии файла есть "_D8.jpg", переименовываем его в "8.jpg"
    elif "_D1.jpg" in filename:
        new_filename = os.path.join(folder_path, "3.jpg")
        # Если файл с таким именем уже существует, пропускаем его
        if not os.path.exists(new_filename):
            os.rename(os.path.join(folder_path, filename), new_filename)
            print(f"Файл {filename} переименован в 3.jpg")
    # Если в названии файла есть "_R.jpg", переименовываем его в "2.jpg"
    elif "_D8.jpg" in filename:
        new_filename = os.path.join(folder_path, "4.jpg")
        # Если файл с таким именем уже существует, пропускаем его
        if not os.path.exists(new_filename):
            os.rename(os.path.join(folder_path, filename), new_filename)
            print(f"Файл {filename} переименован в 4.jpg")
    # Если в названии файла есть "_R.jpg", переименовываем его в "2.jpg"
    elif "_B.jpg" in filename:
        new_filename = os.path.join(folder_path, "5.jpg")
        # Если файл с таким именем уже существует, пропускаем его
        if not os.path.exists(new_filename):
            os.rename(os.path.join(folder_path, filename), new_filename)
            print(f"Файл {filename} переименован в 5.jpg")
    elif filename.endswith(".jpg"):
        new_filename = os.path.join(folder_path, "1.jpg")
        # Если файл с таким именем уже существует, пропускаем его
        if not os.path.exists(new_filename):
            os.rename(os.path.join(folder_path, filename), new_filename)
            print(f"Файл {filename} переименован в 1.jpg")
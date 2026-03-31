import os
import requests
from urllib.parse import urlparse

API_URL = "https://api.github.com/repos/{OWNER}/{REPO}/releases"

OWNER = "ventureoo"
REPO = "PKGBUILDs"

DOWNLOAD_DIRECTORY = "/home/imartem/Projects/pure-mirror/cache"

TOKEN = ""

headers = {}
if TOKEN:
    headers = {'Authorization': f'token {TOKEN}'}

response = requests.get(API_URL.format(OWNER=OWNER, REPO=REPO), headers=headers)
response.raise_for_status()

releses_json = response.json()

os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)

for release in releses_json:
    assets = release.get('assets', [])
    for asset in assets:
        download_url = asset.get('browser_download_url')
        if download_url:
            filename = os.path.basename(urlparse(download_url).path)
            file_path = os.path.join(DOWNLOAD_DIRECTORY, filename)

            if os.path.exists(file_path) and not filename.startswith("pure."):
                print(f"Файл {filename} уже существует. Пропускаем...")
                continue

            print(f"Загрузка файла: {filename}")

            file_response = requests.get(download_url, stream=True)
            if file_response.status_code == 200:
                with open(file_path, 'wb') as f:
                    for chunk in file_response.iter_content(chunk_size=8192):
                        f.write(chunk)
                print(f"Файл {filename} успешно загружен\n")
            else:
                print(f"Ошибка при загрузке файла {filename}: статус-код {file_response.status_code}\n")

print("Работа закончена.")

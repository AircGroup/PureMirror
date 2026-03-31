import os
import subprocess
import shutil

download_dir = '/home/imartem/Projects/pure-mirror/cache'
script_path = '/home/imartem/Projects/pure-mirror/resync.py'

def clean_directory(directory):
    try:
        shutil.rmtree(directory)
    except Exception as e:
        print(f'Ошибка удаления {directory}: {e}')

if __name__ == "__main__":
    clean_directory(download_dir)

    if not os.path.exists(script_path):
        raise FileNotFoundError("Файл resync.py не найден.")

    result = subprocess.run(['/usr/bin/python3', script_path], check=True)

    if result.returncode != 0:
        print('Ошибка запуска скрипта синхронизации.')

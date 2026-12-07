from pprint import pprint
import json
import sys
import requests 
from token_yandex import token

#print(token)
text = input('Введите фразу (на англ. языке): ')
LOCAL_FOLDER = 'SPD-164__cat_img'
REMOTE_FOLDER = '/SPD-164__cat_img'
BASE_URL = "https://cataas.com"
data_file = 'report.json'
total = 0
report = []

encoded_text = text.replace(" ", "%20")


create_response = requests.put('https://cloud-api.yandex.net/v1/disk/resources',
                        params={'path': '/SPD-164__cat_img'},
                        headers={'Authorization': f'OAuth {token}'})

if create_response.status_code not in (201, 409):
    print(f"Не удалось создать папку: {create_response.status_code} {create_response.text}")
    exit(1)
else:
    print('Папка SPD-164__cat_img готова.')



data = requests.get(f"{BASE_URL}/api/cats", params={"limit": 10, "skip": 0})
cats = data.json()


for i, cat in enumerate(cats):
    cat_id = cat["id"]
    filename = f'{LOCAL_FOLDER}/{text}.{i}.jpg'
    remote_path = f'{REMOTE_FOLDER}/{text}.{i}.jpg'
   
    try:
        with open(filename, 'xb') as f:  
            img = requests.get(f"{BASE_URL}/cat/{cat_id}/says/{text}")
            f.write(img.content)
    except FileExistsError:
        print(f"Уже есть: {filename}")

    size_bytes = len(img.content)
    size_kb = round(size_bytes / 1024, 2)

    response = requests.get(
        'https://cloud-api.yandex.net/v1/disk/resources/upload',
        params={'path': remote_path, 'overwrite': 'true'},   
        headers={'Authorization': f'OAuth {token}'}
    )
    if response.status_code != 200:
        print(f"Ошибка получения ссылки: {response.text}")
        continue

    upload_link = response.json().get('href')
    if not upload_link:
        continue

    with open(filename, 'rb') as f:
        put_response = requests.put(upload_link, files={'file': f})

    uploaded_ok = put_response.status_code in (201, 202)
    if uploaded_ok:
        total += 1
        print(f"Загружен: {remote_path}")

    report.append({
        'cat_id':        cat_id,
        'local_file':    filename,
        'remote_path':   remote_path,
        'size_bytes':    size_bytes,
        'size_kb':       size_kb,
        'uploaded':      uploaded_ok,
        'http_status':   put_response.status_code,
    })


    with open(data_file, 'w', encoding='utf-8') as jf:
        json.dump(report, jf, ensure_ascii=False, indent=2)

print(f'Готово. Загружено файлов: {total}')
print(f'Отчёт сохранён в {data_file}')
pprint(report)
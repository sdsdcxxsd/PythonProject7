# Шаг 1 Selenium открывает яндекс.фото в настоящем браузере. Из него берём: user-agent, cookies и ссылки на картинки
# Шаг 2 Библиотека pycurl скачивает картинки подставляя тот же user-agent и те же cookies что и у браузера
import os
import time
from urllib.parse import quote
from io import BytesIO
import pycurl
from selenium import webdriver
from selenium.webdriver.common.by import By

QUERY = "акула"
COUNT = 20
FOLDER = "images"

os.makedirs(FOLDER, exist_ok=True)

driver = webdriver.Chrome()
driver.get("https://yandex.ru/images/search?text=" + quote(QUERY))

time.sleep(3)

for _ in range(3):
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)

user_agent = driver.execute_script("return navigator.userAgent;")

cookies = {}
for c in driver.get_cookies():
    cookies[c["name"]] = c["value"]


all_srcs = driver.execute_script(
    "return Array.from(document.images).map(img => img.src || img.dataset.src);"
)
print("Всего тегов img на странице:", len(all_srcs))
print("Заголовок страницы:", driver.title)              # помогает понять какая старица открылась

links = []
for src in all_srcs:
    # картинки яндекса лежат на сервере avatars.mds.yandex.net остальные иконки пропускаем
    if src and "avatars.mds.yandex.net" in src:
        if src.startswith("//"):
            src = "https:" + src
        if src not in links:             # одинаковые ссылки не повторяем
            links.append(src)

driver.quit()
links = links[:COUNT]
print("Найдено ссылок:", len(links))

def download_with_pycurl(url, user_agent, cookies):
    """скачивает url через pycurl"""
    buffer = BytesIO()                   # сюда pycurl будет складывать скачанные байты
    c = pycurl.Curl()                    # создаём "запрос" pycurl
    c.setopt(pycurl.URL, url)            # какую ссылку скачиваем
    c.setopt(pycurl.USERAGENT, user_agent)   # подставляем user-agent из Selenium
    cookie_line = "; ".join(f"{name}={value}" for name, value in cookies.items())
    c.setopt(pycurl.COOKIE, cookie_line)
    c.setopt(pycurl.FOLLOWLOCATION, True)
    c.setopt(pycurl.TIMEOUT, 15)
    c.setopt(pycurl.WRITEDATA, buffer)
    c.perform()
    code = c.getinfo(pycurl.RESPONSE_CODE)
    c.close()
    return code, buffer.getvalue()


saved = 0
for i, link in enumerate(links, start=1):
    print(f"[{i}/{len(links)}] Скачиваю:", link)
    try:
        code, data = download_with_pycurl(link, user_agent, cookies)
    except Exception as error:
        print("Ошибка при скачивании:", error)
        continue

    if code == 200:
        path = os.path.join(FOLDER, f"{QUERY}_{i}.jpg")
        with open(path, "wb") as file:
            file.write(data)
        saved += 1
        print("Скачано:", path)
    else:
        print("Не удалось скачать, код ответа:", code)

print("Готово. Скачано картинок:", saved)
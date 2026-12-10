<p align="right">
  <img src="static/img/logo.png" alt="НУ «Запорізька політехніка»" height="75">
</p>

**Національний університет «Запорізька політехніка»** | Кафедра програмних засобів | Група **КНТ-216м**  
**Розробники:** Анжеліка Сімак, Микола Дубіль, Ірина Панченко, Роман Маряхін

# Розумна тепличка (Фітобокс) - Проєкт IoT

Цей проєкт є веб-додатком для моніторингу та управління параметрами розумної теплиці. Розроблено в рамках лабораторних робіт з дисципліни «Проєктування та моделювання IoT-систем».

## 🏗️ Архітектура рішення

Система побудована за архітектурою MTV (Model-Template-View) на базі Django. Серверна частина розгорнута за допомогою стеку: Django, uWSGI, Supervisor, Nginx.

## ⚠️ ВАЖЛИВО: Налаштування MongoDB (Крок 0)

Оскільки в Лабораторній роботі №2 проєкт використовує NoSQL базу даних MongoDB, перед запуском сайту необхідно встановити та запустити сервер MongoDB. Django не запускає її автоматично!

**Для Windows:**
1. Скачайте інсталятор MongoDB Community Server з офіційного сайту.
2. Під час встановлення обов'язково залиште галочку "Install as a Service".
3. Перевірте, що служба працює: натисніть `Win + R`, введіть `services.msc`. Знайдіть MongoDB Server — вона має бути в статусі "Виконується" (Running).
4. Встановіть драйвер для Python: `pip install pymongo`

**Для Linux / macOS:**
1. Встановіть MongoDB (наприклад, `sudo apt install mongodb-org`).
2. Запустіть її у фоні: `sudo mongod --dbpath ~/data/db --fork --logpath ~/data/db/mongod.log`
3. Встановіть драйвер для Python: `pip install pymongo`

---
**Оновлення для ЛР №5 (автентифікація та `.env`):**
У конфігураційному файлі `mongod.cfg` увімкнено авторизацію (`security.authorization: enabled`), створено користувача з правами `readWrite` на бази проєкту, а рядок підключення `MONGO_URI` винесено в локальний файл `.env` (доданий до `.gitignore`, у репозиторій не завантажується). Перед запуском проєкту переконайтеся, що у вас локально створено `.env` з актуальним `MONGO_URI`.

---
## ⚙️ Керівництво програміста (Як запустити)

Існує два способи запуску проєкту. Обов'язково переконайтеся, що MongoDB запущена (див. Крок 0).

### Варіант 1: Швидкий запуск (Перевірка працездатності)
Цей спосіб не потребує налаштування серверів і підходить для будь-якої ОС.
1. Клонуйте репозиторій та перейдіть у папку:
   `git clone https://github.com/Lika-25/GreenBox-IoT.git`
   `cd GreenBox`
2. Створіть віртуальне середовище та встановіть залежності:
   `python3 -m venv env`
   `source env/bin/activate`  # Для Windows: `env\Scripts\activate`
3. `pip install -r requirements.txt`
4. Виконайте міграції бази даних:
   `python manage.py migrate`
5. Запустіть сервер розробки:
   `python manage.py runserver`

Додаток буде доступний за адресою: `http://127.0.0.1:8000/`

### Варіант 2: Production-запуск (через Nginx та uWSGI)
Увага! Цей спосіб вимагає Linux-середовища.
Перед запуском обов'язково відредагуйте шляхи у файлах конфігурації! У файлах `uwsgi.ini` та `deploy/supervisor_greenbox.conf` замініть `/path/to/your/project/GreenBox` на ваш реальний шлях до папки з проєктом.

1. Запуск uWSGI: `uwsgi --ini uwsgi.ini` (Зупинити: `Ctrl+C`)
2. Налаштування Supervisor:
   `sudo cp deploy/supervisor_greenbox.conf /etc/supervisor/conf.d/greenbox.conf`
   `sudo supervisorctl reread`
   `sudo supervisorctl update`
   `sudo supervisorctl start greenbox`
3. Налаштування Nginx:
   `sudo cp deploy/nginx_greenbox.conf /etc/nginx/sites-available/greenbox`
   `sudo ln -s /etc/nginx/sites-available/greenbox /etc/nginx/sites-enabled/`
   `sudo rm /etc/nginx/sites-enabled/default`
   `sudo nginx -t`
   `sudo service nginx restart`

Додаток буде доступний за адресою: `http://localhost:9000/`

---

## 📊 Лабораторна робота 1: Створення проєкту Django

### 👥 Розподіл завдань у команді Л1
- **Анжеліка** — базовий каркас, налаштування серверної частини, загальний інтерфейс та моделі.
- **Микола** — розробка модуля датчиків (`sensors`).
- **Ірина** — розробка модуля аналітики (`analytics`).
- **Роман** — розробка модуля безпеки (`security`).

### 🎥 Відео-демонстрація
*   **Лабораторна робота 1 (Анжеліка):** [Посилання на відео](https://youtu.be/n1K6-OzKbkU?si=Lq46PClZI6sj6f_L)
*   **Лабораторна робота 1 (Микола):** [Посилання на відео](https://youtu.be/429vZummelk?si=gDVx_Cz0h38R0Kup)
*   **Лабораторна робота 1 (Ірина):** [Посилання на відео](https://youtu.be/s9_31AZQcGI?si=dP4EtxNofKW9vmPq)
*   **Лабораторна робота 1 (Роман):** [Посилання на відео](https://youtu.be/rjY7RclCRqQ)


---

## 📊 Лабораторна робота 2: Зберігання IoT-даних у базах даних NoSQL (MongoDB)

У ході виконання лабораторної роботи №2 до проєкту було додано нереляційну базу даних MongoDB (за допомогою драйвера PyMongo) для зберігання різних типів даних системи.

### 👥 Розподіл завдань у команді Л2 та сторінки для перевірки:
- **Анжеліка** (БД користувачів): 👉 `http://localhost:9000/users/`
- **Микола** (БД обладнання): 👉 `http://localhost:9000/sensors/`
- **Ірина** (БД методів аналізу): 👉 `http://localhost:9000/analytics/`
- **Роман** (БД кіберпогроз): 👉 `http://localhost:9000/security/`

*(Примітка: при запуску через `python manage.py runserver` використовується порт 8000, наприклад: `http://127.0.0.1:8000/users/`, `/sensors/`, `/analytics/`, `/security/`).*

### ⚙️ Керівництво програміста (Як запустити на прикладі БД користувачів):
1. Переконайтеся, що MongoDB запущена (наприклад: `sudo mongod --dbpath ~/data/db --fork --logpath ~/data/db/mongod.log`).
2. Запустіть скрипти для наповнення баз даних (у корені проєкту). Кожен учасник розробив свій скрипт для відповідного модуля:
   - `python mongo_users.py`      # Для БД користувачів (Анжеліка)
   - `python mongo_sensors.py`    # Для БД обладнання (Микола)
   - `python mongo_analytics.py`  # Для БД аналізу (Ірина)
   - `python mongo_security.py`   # Для БД кіберзагроз (Роман)
3. Перейдіть за посиланнями зі списку вище (наприклад, `/users/`), щоб побачити дані з MongoDB у веб-інтерфейсі.

### 🎥 Відео-демонстрація
*   **Лабораторна робота 2 (Анжеліка):** [Посилання на відео](https://youtu.be/xwb3Hdh-Kdo?si=kF4j7dTOTkhrTM4o)
*   **Лабораторна робота 2 (Микола):** [Посилання на відео](https://youtu.be/zTC3ShHttgc)
*   **Лабораторна робота 2 (Ірина):** [Посилання на відео](https://youtu.be/zhcvyaFTW5Q)
*   **Лабораторна робота 2 (Роман):** [Посилання на відео](https://youtu.be/cZPLCfZDYmk)

---

## 📊 Лабораторна робота 3: Технології зв'язку в IoT системах (MQTT)

У ході виконання лабораторної роботи №3 реалізовано обмін даними за протоколом MQTT (брокер Eclipse Mosquitto `127.0.0.1:1883`, топіки `greenbox/sensors/data` та `greenbox/security/alerts`).

### 👥 Розподіл завдань у команді Л3:
- **Ірина** (`analytics3`) — формат JSON телеметрії, `analytics/mqtt_listener.py` та `analytics/simulate_sensors.py`.
- **Микола** (`lab3_sensors`) — видавець показників датчиків `sensors/mqtt_publisher.py`.
- **Роман** (`security3`) — симулятор атак `security/attack_generator.py`.
- **Анжеліка** (`lab_3`) — моніторинг та виявлення атак `security/attack_monitor.py` (перевірка меж, токенів, анти-флуд, алерти та запис у MongoDB `cyber_threats`) та зведення модулів.

### ⚙️ Керівництво програміста (Як запустити та перевірити ЛР №3):
1. Переконайтеся, що запущені MongoDB та брокер Mosquitto (`127.0.0.1:1883`), і встановлено `paho-mqtt` та `pymongo`.
2. Запустіть у терміналах обробники:
   - `python3 analytics/mqtt_listener.py`
   - `python3 security/attack_monitor.py`
3. Перевірте нормальні сценарії та генерацію атак:
   - `python3 analytics/simulate_sensors.py good`
   - `python3 -c "from security.attack_generator import run_attack; print(run_attack('spoofing', 'Spoofing test'))"`

### 🎥 Відео-демонстрація
*   **Лабораторна робота 3 (Анжеліка):** [Посилання на відео](https://youtu.be/2409DY0-w68?si=lJx3WZ552LjKdVGN)
*   **Лабораторна робота 3 (Микола):** [Посилання на відео](https://youtu.be/LwXNhwMqU6A)
*   **Лабораторна робота 3 (Ірина):** [Посилання на відео](https://youtu.be/_q2aEYNROPo?si=5Wk_VQpTF-zaffX1)
*   **Лабораторна робота 3 (Роман):** [Посилання на відео](https://youtu.be/2AjZC3UGor8)

---

## 📊 Лабораторна робота 4: Застосування алгоритмів машинного навчання для IoT-даних (Python, Scikit-learn)

**Мета:** навчитись використовувати розширення мови Python (`NumPy`, `Pandas`, `Scikit-learn`) для аналізу IoT-даних та розширити проєкт відповідно до індивідуальних завдань.

### 👥 Розподіл завдань у команді Л4 та сторінки для перевірки:
- **Анжеліка** (`lab_4_access_statistics`) — Статистика доступу — дашборд (`analytics/access_analytics.py`, `templates/analytics/access_dashboard.html`): 👉 `http://127.0.0.1:8000/analytics/access/`
- **Ірина** (`analytics4`) — Прогнозування роботи теплиці на певний період (`analytics/forecasting.py`, прогноз значень на різні періоди та з різним кроком): 👉 `http://127.0.0.1:8000/analytics/forecast/`.
- **Роман** (`lab_4_security_ml`) — Класифікація атак (`security/attack_ml.py`, `RandomForestClassifier` на 4 класи: норма, `spoofing`, `dos-флуд`, `auth_fail`): 👉 `http://127.0.0.1:8000/security/ml/`
- **Микола** (`lab4_sensors_ml`) — Статистика сумарних даних за відповідними датчиками та виявлення аномалій (`sensors/sensor_analytics.py`): 👉 `http://127.0.0.1:8000/sensors/ml/`

### ⚙️ Керівництво програміста (Як запустити та перевірити ЛР №4):
1. Переконайтеся, що сервер **MongoDB** запущений (див. Крок 0), а в залежностях встановлені `numpy`, `pandas`, `scikit-learn` та `pymongo` (`pip install -r requirements.txt`).
2. Запустіть вебсервер Django з кореня проєкту:
   `python manage.py runserver`
3. Відкрийте у браузері дашборди для перевірки роботи моделей і статистики:
   - Статистика доступу (Анжеліка): `http://127.0.0.1:8000/analytics/access/`
   - Класифікація атак (Роман): `http://127.0.0.1:8000/security/ml/`
   - Аналітика та аномалії датчиків (Микола): `http://127.0.0.1:8000/sensors/ml/`
   - Прогнозування роботи теплиці (Ірина): відкрийте сторінку прогнозування в розділі аналітики (та за потреби передайте параметри горизонту й кроку прогнозування).
4. Для перевірки того, що моделі коректно працюють на даних із БД, можна заздалегідь наповнити колекції через скрипти з ЛР №2 (`python mongo_users.py`, `python mongo_sensors.py`, `python mongo_analytics.py`, `python mongo_security.py`) та оновити сторінку дашборду.

### 🎥 Відео-демонстрація
*   **Лабораторна робота 4 (Анжеліка):** [Посилання на відео](https://youtu.be/T9MxQpFujV0?si=oqilO-pvshYO8tfL)
*   **Лабораторна робота 4 (Микола):** [Посилання на відео](https://youtu.be/XvOzNvRiJG4)
*   **Лабораторна робота 4 (Ірина):** [Посилання на відео](https://youtu.be/wVg-MiKuq5c?si=PsGuVa_rh1RvaetA)
*   **Лабораторна робота 4 (Роман):** [Посилання на відео](https://youtu.be/TTrWMRIMYXQ)

---

## 📊 Лабораторна робота 5: Аналіз безпеки та захист IoT-даних
У ході виконання лабораторної роботи №5 проведено аудит безпеки системи GreenBox, виявлено вразливості вихідної архітектури (ЛР №1–4) та впроваджено механізми захисту: власну PKI (OpenSSL), TLS-шифрування MQTT (порт `8883`), контроль доступу (ACL), перевірку цілісності повідомлень (`HMAC-SHA256`) та автентифікацію в MongoDB. Повний звіт оформлено в окремому файлі [`SECURITY_ASSESSMENT_REPORT.md`](SECURITY_ASSESSMENT_REPORT.md).

### 👥 Розподіл завдань у команді Л5 та гілки:
- **Анжеліка** (`lab_5_security`) — PKI (генерація CA, сертифікатів та ключів через OpenSSL), TLS для MQTT-брокера (порт `8883`), захист/автентифікація MongoDB та оформлення звіту.
- **Роман** — обов'язкова автентифікація та правила ACL у Mosquitto (`mosquitto/acl.conf`, `mosquitto/passwords.txt`) та негативне тестування відмов у доступі (`security/access_control_tests.py`).
- **Ірина** (`lab5_analytics` / `lab_5_security`) — матриця загроз STRIDE для вихідної системи та перевірка достовірності/цілісності даних датчиків (`analytics/integrity.py`, інтеграція в `analytics/mqtt_listener.py`).
- **Микола** — захоплення та порівняння мережевого трафіку у Wireshark («До» на порту `1883` та «Після» з TLS на порту `8883`) і оцінка накладних витрат (latency, розмір пакетів, overhead).

### ⚙️ Керівництво програміста (Як запустити та перевірити ЛР №5):
1. Переконайтеся, що MongoDB запущена з увімкненою авторизацією (`security.authorization: enabled` у `mongod.cfg`), а у корені проєкту створено локальний файл `.env` із `MONGO_URI` (див. Крок 0).
2. Переконайтеся, що локально згенеровані сертифікати та ключі розміщені в `mosquitto/certs/` (приватні ключі `*.key` залишаються лише локально і не додаються до Git).
3. Запустіть брокер Mosquitto з конфігурацією TLS на порту `8883` (з увімкненою перевіркою сертифікатів `require_certificate true` та правилами ACL).
4. Запустіть обробники й перевірки:
   - слухач із перевіркою цілісності (`HMAC-SHA256`): `python analytics/mqtt_listener.py`
   - негативні тести доступу та ACL: `python security/access_control_tests.py`
5. Відкрийте повний звіт з аудиту й тестування у файлі [`SECURITY_ASSESSMENT_REPORT.md`](SECURITY_ASSESSMENT_REPORT.md).

### 🎥 Відео-демонстрація
* **Лабораторна робота 5 (Анжеліка):** [Посилання на відео](https://youtu.be/vYUzTn63SSc?si=FYC7vpgGh1E5i5tq)
* **Лабораторна робота 5 (Микола):** Посилання на відео
* **Лабораторна робота 5 (Ірина):** [Посилання на відео](https://youtu.be/iwBgw4Ugmuk?si=7Gkw5w_vbTSxZioR)
* **Лабораторна робота 5 (Роман):** [Посилання на відео](https://youtu.be/GdQGjzpi0Cg)

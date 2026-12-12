<p align="right">
  <img src="static/img/logo.png" alt="НУ «Запорізька політехніка»" height="75">
</p>

**Національний університет «Запорізька політехніка»** | Кафедра програмних засобів | Група **КНТ-216м**  
**Розробники:** Анжеліка Сімак, Микола Дубіль, Ірина Панченко, Роман Маряхін

# Розумна тепличка (Фітобокс) - Проєкт IoT

Цей проєкт є веб-додатком для моніторингу та управління параметрами розумної теплиці. Розроблено в рамках лабораторних робіт з дисципліни «Проєктування та моделювання IoT-систем».

## 🏗️ Архітектура рішення
Система побудована за архітектурою MTV (Model-Template-View) на базі Django. 
Серверна частина розгорнута за допомогою стеку: Django, uWSGI, Supervisor, Nginx.

---

## ⚠️ ВАЖЛИВО: Налаштування MongoDB (Крок 0)
Оскільки в Лабораторній роботі №2 проєкт використовує NoSQL базу даних MongoDB, **перед запуском сайту необхідно встановити та запустити сервер MongoDB**. Django не запускає її автоматично!

**Для Windows:**
1. Скачайте інсталятор MongoDB Community Server з офіційного сайту.
2. Під час встановлення обов'язково залиште галочку **"Install as a Service"**.
3. Перевірте, що служба працює: натисніть `Win + R`, введіть `services.msc`. Знайдіть **MongoDB Server** — вона має бути в статусі "Виконується" (Running).
4. Встановіть драйвер для Python: `pip install pymongo`

**Для Linux / macOS:**
1. Встановіть MongoDB (наприклад, `sudo apt install mongodb-org`).
2. Запустіть її у фоні:
   ```bash
   sudo mongod --dbpath ~/data/db --fork --logpath ~/data/db/mongod.log
3. Встановіть драйвер для Python: `pip install pymongo`

## ⚙️ Керівництво програміста (Як запустити)

Існує два способи запуску проєкту. Обов'язково переконайтеся, що MongoDB запущена (див. Крок 0). 

### Варіант 1: Швидкий запуск (Перевірка працездатності)
Цей спосіб не потребує налаштування серверів і підходить для будь-якої ОС.

1. Клонуйте репозиторій та перейдіть у папку:
   ```bash
   git clone https://github.com/Lika-25/GreenBox-IoT.git
   cd GreenBox
2. Створіть віртуальне середовище та встановіть залежності:
   ```bash
   python3 -m venv env
   source env/bin/activate  # Для Windows: env\Scripts\activate
   pip install -r requirements.txt
3. Виконайте міграції бази даних:
   ```bash
   python manage.py migrate
4. Запустіть сервер розробки:
   ```bash
   python manage.py runserver
Додаток буде доступний за адресою: http://127.0.0.1:8000/

### Варіант 2: Production-запуск (через Nginx та uWSGI)
Увага! Цей спосіб вимагає Linux-середовища.

**Перед запуском обов'язково відредагуйте шляхи у файлах конфігурації!**
У файлах uwsgi.ini та deploy/supervisor_greenbox.conf замініть /path/to/your/project/GreenBox на ваш реальний шлях до папки з проєктом.

1. Запуск uWSGI:
   ```bash
   uwsgi --ini uwsgi.ini
(Зупинити: Ctrl+C)

2. Налаштування Supervisor:
   ```bash
   sudo cp deploy/supervisor_greenbox.conf /etc/supervisor/conf.d/greenbox.conf
   sudo supervisorctl reread
   sudo supervisorctl update
   sudo supervisorctl start greenbox
3. Налаштування Nginx:
   ```bash
   sudo cp deploy/nginx_greenbox.conf /etc/nginx/sites-available/greenbox
   sudo ln -s /etc/nginx/sites-available/greenbox /etc/nginx/sites-enabled/
   sudo rm /etc/nginx/sites-enabled/default
   sudo nginx -t
   sudo service nginx restart
  
Додаток буде доступний за адресою: `http://localhost:9000/`

## 📊 Лабораторна робота 1: Створення проєкту Django

### 👥 Розподіл завдань у команді Л1
*   **Анжеліка** — базовий каркас, налаштування серверної частини, загальний інтерфейс та моделі.
*   **Микола** — розробка модуля датчиків (sensors).
*   **Ірина** — розробка модуля аналітики (analytics).
*   **Роман** — розробка модуля безпеки (security).

### 🎥 Відео-демонстрація
*   **Лабораторна робота 1 (Анжеліка):** [Посилання на відео](https://youtu.be/n1K6-OzKbkU?si=Lq46PClZI6sj6f_L)
*   **Лабораторна робота 1 (Микола):** [Посилання на відео](https://youtu.be/429vZummelk?si=gDVx_Cz0h38R0Kup)
*   **Лабораторна робота 1 (Ірина):** [Посилання на відео](https://youtu.be/s9_31AZQcGI?si=dP4EtxNofKW9vmPq)
*   **Лабораторна робота 1 (Роман):** [Посилання на відео](https://youtu.be/rjY7RclCRqQ)



## 📊 Лабораторна робота 2: Зберігання IoT-даних у базах даних NoSQL (MongoDB)

У ході виконання лабораторної роботи №2 до проєкту було додано нереляційну базу даних **MongoDB** (за допомогою драйвера `PyMongo`) для зберігання різних типів даних системи.

### 👥 Розподіл завдань у команді Л2 та сторінки для перевірки:

*   **Анжеліка (БД користувачів):** 👉 [http://localhost:9000/users/](http://localhost:9000/users/)
*   **Микола (БД обладнання):** 👉 [http://localhost:9000/sensors/](http://localhost:9000/sensors/)
*   **Ірина (БД методів аналізу):** 👉 [http://localhost:9000/analytics/](http://localhost:9000/analytics/)
*   **Роман (БД кіберпогроз):** 👉 [http://localhost:9000/security/](http://localhost:9000/security/)

*(Примітка: при запуску через `python manage.py runserver` використовується порт `8000`, наприклад: `http://127.0.0.1:8000/users/`, `/sensors/`, `/analytics/`, `/security/`).*

### ⚙️ Керівництво програміста (Як запустити на прикладі БД користувачів):

1. Переконайтеся, що MongoDB запущена
(наприклад: `sudo mongod --dbpath ~/data/db --fork --logpath ~/data/db/mongod.log`).

2. Запустіть скрипти для наповнення баз даних (у корені проєкту).
Кожен учасник розробив свій скрипт для відповідного модуля:
   ```bash
   python mongo_users.py      # Для БД користувачів (Анжеліка)
   python mongo_sensors.py    # Для БД обладнання (Микола)
   python mongo_analytics.py  # Для БД аналізу (Ірина)
   python mongo_security.py   # Для БД кіберзагроз (Роман)

3. Перейдіть за посиланнями зі списку вище (наприклад, /users/), щоб побачити дані з MongoDB у веб-інтерфейсі.

## 🎥 Відео-демонстрація
*   **Лабораторна робота 2 (Анжеліка):** [Посилання на відео](https://youtu.be/xwb3Hdh-Kdo?si=kF4j7dTOTkhrTM4o)
*   **Лабораторна робота 2 (Микола):** [Посилання на відео](https://youtu.be/zTC3ShHttgc)
*   **Лабораторна робота 2 (Ірина):** [Посилання на відео](https://youtu.be/zhcvyaFTW5Q)
*   **Лабораторна робота 2 (Роман):** [Посилання на відео](https://youtu.be/cZPLCfZDYmk)

## 📊 Лабораторна робота 3: Технології зв'язку в IoT системах (MQTT)

У ході виконання лабораторної роботи №3 реалізовано обмін даними між підсистемами за протоколом **MQTT** (шаблон *Publisher — Subscriber*) через брокер **Eclipse Mosquitto** (`127.0.0.1:1883`).

- **Брокер MQTT:** `127.0.0.1:1883` (`Mosquitto`)
- **Основний топік телеметрії:** `greenbox/sensors/data`
- **Топік сповіщень безпеки:** `greenbox/security/alerts`

### 👥 Розподіл завдань у команді Л3:
- **Ірина (`analytics3`):** формат JSON телеметрії, обробник повідомлень `analytics/mqtt_listener.py` (збереження звітів у MongoDB) та генератор сценаріїв `analytics/simulate_sensors.py` (`good`, `warning`, `danger`).
- **Микола (`lab3_sensors`):** видавець показників датчиків `sensors/mqtt_publisher.py` у топік `greenbox/sensors/data`.
- **Роман (`security3`):** симулятор атак `security/attack_generator.py` (`spoofing`, `auth_fail`, `dos`).
- **Анжеліка (`lab_3`):** інтеграція модулів у гілку `lab_3`, модуль виявлення атак та аномалій `security/attack_monitor.py` (перевірка меж показників, токенів, анти-флуд, публікація алертів та запис загроз у MongoDB `cyber_threats`).

### ⚙️ Керівництво програміста (Як запустити та перевірити ЛР №3):

1. Переконайтеся, що запущені **MongoDB** та брокер **Mosquitto**:
   ```bash
   sudo service mongod start
   sudo service mosquitto start
(Або запустіть брокер у консолі: `mosquitto -v`)
> **Примітка для Windows / PowerShell при запуску `mongod`:** якщо запускаєте сервер командою з `--dbpath` та `--logpath` (наприклад, `mongod --dbpath "C:\data\db" --logpath "C:\data\db\mongod.log"`), **попередньо створіть папку `C:\data\db`** (наприклад, `mkdir C:\data\db` або `New-Item -ItemType Directory -Force -Path C:\data\db`), інакше `mongod` завершиться з помилкою відкриття лог-файлу (`FileNotOpen`). Окремих файлів бази даних у репозиторії немає — MongoDB зберігає дані у каталозі `dbPath` та заповнюється скриптами `mongo_*.py` і роботою застосунку.
> 
2. Переконайтеся, що встановлені залежності `paho-mqtt` та `pymongo` (`pip install paho-mqtt pymongo` або через пакетний менеджер ОС).
3. Запустіть слухач аналітики та моніторинг атак (в окремих терміналах з кореня проєкту):
   ```bash
   python3 analytics/mqtt_listener.py
   python3 security/attack_monitor.py
   ```
4. Перевірте передачу нормальних сценаріїв телеметрії:
   ```bash
   python3 analytics/simulate_sensors.py good
   python3 analytics/simulate_sensors.py warning
   python3 analytics/simulate_sensors.py danger
   ```
   (Або запустіть видавець датчиків: `python3 sensors/mqtt_publisher.py`)

5. Перевірте виявлення атак (`spoofing`, `auth_fail`, `dos`) за допомогою `security/attack_generator.py` та переконайтеся, що в консолі з'являються сповіщення про атаки, надсилаються алерти у `greenbox/security/alerts` і додаються записи у MongoDB (`cyber_threats`).
   ```bash
   python3 -c "from security.attack_generator import run_attack; print(run_attack('spoofing', 'Spoofing test'))"
   python3 -c "from security.attack_generator import run_attack; print(run_attack('auth_fail', 'Auth fail test'))"
   python3 -c "from security.attack_generator import run_attack; print(run_attack('dos', 'DoS test'))"
   ```
## 🎥 Відео-демонстрація
*   **Лабораторна робота 3 (Анжеліка):** [Посилання на відео](https://youtu.be/2409DY0-w68?si=lJx3WZ552LjKdVGN)
*   **Лабораторна робота 3 (Микола):** [Посилання на відео](https://youtu.be/LwXNhwMqU6A)
*   **Лабораторна робота 3 (Ірина):** [Посилання на відео](https://youtu.be/_q2aEYNROPo?si=5Wk_VQpTF-zaffX1)
*   **Лабораторна робота 3 (Роман):** [Посилання на відео](https://youtu.be/2AjZC3UGor8)

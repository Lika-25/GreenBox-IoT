# Security Assessment Report — GreenBox IoT (Лабораторна робота №5)

**Мета роботи:** провести аудит безпеки IoT-системи GreenBox, виявити вразливості вихідної архітектури, впровадити PKI, TLS-шифрування MQTT (порт `8883`), контроль доступу (ACL), перевірку цілісності повідомлень та автентифікацію MongoDB.

---

## 1. Матриця загроз STRIDE для вихідної системи
> **Відповідальна:** Ірина  
У вихідній незахищеній системі, розробленій в межах лабораторних 1–4, Mosquitto приймав анонімні підключення на стандартному порту 1883 без використання ACL, приватні ключі та сертифікати для mTLS ще не були використані і підключені, а повідомлення з показниками датчиків приймалися без перевірок джерела та підпису.

| Компонент / Потік | S (Spoofing) | T (Tampering) | R (Repudiation) | I (Information Disclosure) | D (Denial of Service) | E (Elevation of Privilege) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **MQTT-брокер та топіки (`greenbox/...`)** | Анонімне підключення до брокера на порту 1883 та публікація в топіки без перевірки логіна, пароля чи клієнтського сертифіката| | | | | |
| **Датчики / генератор даних** | | | | | | |
| **База даних MongoDB** | | | | | | |
| **Вебінтерфейс / API Django** | | | | | | |

### Перевірка цілісності та достовірності даних датчиків

Для захисту даних датчиків від спуфінгу та темперінгу застосовується поєднання перевірки джерела та підпису HMAC-SHA256:

1. Перевірка джерела: у JSON-повідомленні перевіряється наявність ідентифікатора джерела та його відповідність списку дозволених джерел. Повідомлення з невідомим або порожнім джерелом не записуються в MongoDB.

2. Контроль актуальності: перевіряється коректність мітки часу та допустиме відхилення від поточного щоб відкидати старі або повторні пакети.

3. Перевірка цілісності через HMAC: відправник формує JSON без поля HMAC і обчислює геш HMAC-SHA256 на спільному секретному ключі. mqtt_listener.py перераховує очікуваний HMAC тим же алгоритмом і порівнює його за допомогою hmac.compare_digest. Якщо хоча б одне число або поле було змінено після підпису, геші не збігаються і в результаті повідомлення відхиляється та не потрапляє до колекції analytics_reports та прогнозних моделей.
---

## 2. Дампи мережевих пакетів (Wireshark: «До» та «Після»)
> **Відповідальний:** Микола  
> *Що сюди додати:* скріншоти захоплення трафіку у Wireshark та коротке пояснення різниці.

### 2.1. «До» впровадження захисту (відкритий трафік, порт `1883`)
- Скріншот пакета MQTT у Wireshark, де відкритим текстом видно топік, payload, логіни/токени.
- Короткий коментар, які саме дані перехоплюються без шифрування.

### 2.2. «Після» впровадження TLS (зашифрований трафік, порт `8883`)
- Скріншот TLS-трафіку у Wireshark після увімкнення шифрування на брокері (видно `Client Hello` / `Application Data`, вміст пакета не читається).

---

## 3. Схема PKI та захист каналів зв'язку і БД
> **Відповідальна:** Анжеліка  
> *Що сюди додати:* схему/опис генерації сертифікатів OpenSSL, налаштування TLS у Mosquitto та захисту MongoDB (приватні ключі `.key` до репозиторію не завантажуються).

### 3.1. Генерація CA, сертифікатів та ключів (OpenSSL)
Для забезпечення взаємної автентифікації вузлів та шифрування трафіку розгорнуто власну інфраструктуру відкритих ключів (PKI) за допомогою утиліти **OpenSSL**. Публічні сертифікати збережено в каталозі `mosquitto/certs/`, а приватні ключі (`*.key`) додано до `.gitignore` і не завантажуються в репозиторій.

**Виконані команди генерації:**
1. **Кореневий центр сертифікації (Root CA):**
   ```bash
   openssl genrsa -out mosquitto/certs/ca.key 2048
   openssl req -x509 -new -nodes -key mosquitto/certs/ca.key -sha256 -days 365 -out mosquitto/certs/ca.crt -subj "/CN=GreenBox-Root-CA"
   ```
2. **Сертифікат MQTT-брокера (Server):**
   ```bash
   openssl genrsa -out mosquitto/certs/server.key 2048
   openssl req -new -key mosquitto/certs/server.key -out mosquitto/certs/server.csr -subj "/CN=localhost"
   openssl x509 -req -in mosquitto/certs/server.csr -CA mosquitto/certs/ca.crt -CAkey mosquitto/certs/ca.key -CAcreateserial -out mosquitto/certs/server.crt -days 365 -sha256
   ```
3. **Клієнтський сертифікат для пристроїв / сервісів (Client, mTLS):**
   ```bash
   openssl genrsa -out mosquitto/certs/client.key 2048
   openssl req -new -key mosquitto/certs/client.key -out mosquitto/certs/client.csr -subj "/CN=greenbox-client"
   openssl x509 -req -in mosquitto/certs/client.csr -CA mosquitto/certs/ca.crt -CAkey mosquitto/certs/ca.key -CAcreateserial -out mosquitto/certs/client.crt -days 365 -sha256
   ```
**Схема довіри PKI:**
<p align="center">
<img width="500" height="465" alt="image" src="https://github.com/user-attachments/assets/5296b8ef-bc45-4c0f-8b7a-6a5488aa9c75" />
</p>

* Кореневий сертифікат ca.crt виступає єдиним центром довіри, яким підписані як сертифікат брокера (server.crt), так і клієнтський сертифікат (client.crt).
* Під час встановлення TLS-з'єднання клієнт перевіряє дійсність server.crt за допомогою ca.crt, а брокер у режимі взаємної автентифікації (mTLS) перевіряє клієнтський сертифікат client.crt перед дозволом на підключення.

### 3.2. Впровадження TLS для MQTT (порт `8883`)
У конфігураційному файлі mosquitto/mosquitto.conf увімкнено захищений слухач на порту 8883 із обов'язковою перевіркою сертифікатів:
   ```bash
   listener 8883 127.0.0.1
   cafile mosquitto/certs/ca.crt
   certfile mosquitto/certs/server.crt
   keyfile mosquitto/certs/server.key
   require_certificate true
   ```
Підключення Python-клієнтів (paho-mqtt) до захищеного порту виконується через налаштування TLS (tls_set(...)):
   ```bash
    client.tls_set(
      ca_certs="mosquitto/certs/ca.crt",
      certfile="mosquitto/certs/client.crt",
      keyfile="mosquitto/certs/client.key",
  )
  client.connect("127.0.0.1", 8883)
   ```

### 3.3. Захист збережених даних (MongoDB)
Для захисту збережених даних на рівні локальної СУБД MongoDB виконано такі заходи:

1. Принцип найменших привілеїв: у базі admin створено обліковий запис greenbox_app із правами readWrite виключно на робочі бази даних проєкту (GreenBox_Analytics_DB, GreenBox_Sensors_DB, GreenBox_Users_DB).
2. Обов'язкова автентифікація: у конфігураційному файлі mongod.cfg активовано параметр security.authorization: enabled та перезапущено службу MongoDB, що повністю заблокувало анонімний доступ до БД.
3. Захищене зберігання рядка підключення: параметр MONGO_URI (з логіном, паролем та authSource=admin) винесено в локальний файл .env (доданий до .gitignore) і зчитується застосунком через змінну середовища os.getenv("MONGO_URI").

---

## 4. Демонстрація відмови у доступі (ACL та невалідні сертифікати)
> **Відповідальний:** Роман

Для обмеження доступу клієнтів на рівні MQTT-брокера Mosquitto впроваджено обов'язкову автентифікацію (`allow_anonymous false`, файл облікових записів `mosquitto/passwords.txt`) та рольову модель авторизації за принципом найменших привілеїв у файлі `mosquitto/acl.conf`.

### 4.1. Налаштування правил ACL у Mosquitto (`mosquitto/acl.conf`)

| Роль / Користувач | Дозволені топіки | Права доступу | Призначення та обмеження |
| :--- | :--- | :---: | :--- |
| **`sensor_node`** | `greenbox/sensors/data` | `write` | Лише відправка телеметрії датчиків; читання чужих даних та запис у системні топіки заборонено. |
| **`analytics_service`** | `greenbox/sensors/#` | `read` | Лише зчитування потоку даних для аналітики; підміна показників (`write`) заборонена. |
| **`security_monitor`** | `greenbox/sensors/#`<br>`greenbox/security/#` | `read`<br>`readwrite` | Моніторинг трафіку датчиків та публікація алертів у розділі безпеки. |
| **`admin_panel`** | `greenbox/#` | `readwrite` | Повний адміністративний доступ до всіх топіків системи. |

```text
# mosquitto/acl.conf
user sensor_node
topic write greenbox/sensors/data

user analytics_service
topic read greenbox/sensors/#

user security_monitor
topic read greenbox/sensors/#
topic readwrite greenbox/security/#

user admin_panel
topic readwrite greenbox/#
```

### 4.2. Результати негативного тестування (`security/access_control_tests.py`)

Для перевірки коректності відмов розроблено тестовий скрипт на базі `paho-mqtt` (протокол **MQTT v5**, який повертає явні коди відмови брокера).

#### Тест 1 — Анонімне підключення та невалідний сертифікат (TLS, порт `8883`)
1. **Підключення без логіна та пароля:** брокер відхиляє з'єднання через директиву `allow_anonymous false`.
2. **Підключення до захищеного порту `8883` без валідного CA-сертифіката:** з'єднання блокується на транспортному/TLS-рівні (`ConnectionRefusedError` / `SSLCertVerificationError`).

*(Примітка: після активації TLS-сертифікатів на порту `8883` у `mosquitto.conf` цей тест фіксує `ssl.SSLCertVerificationError`).*

```text
=== ТЕСТ 1: Підключення без логіна та пароля ===
Результат брокера: Not authorized

=== ТЕСТ 2: Підключення до TLS (порт 8883) без валідного сертифіката ===
Відмова: ConnectionRefusedError: [WinError 10061] No connection could be made because the target machine actively refused it
```

#### Тест 2 — Порушення правил ACL (спроба доступу `sensor_node` до чужих топіків)
Авторизований клієнт `sensor_node` виконує три дії:
- **Дозволена публікація** в `greenbox/sensors/data` (`mid=1`) — дозволено ACL (`No matching subscribers` означає, що брокер прийняв пакет, але в цей момент немає активних підписників).
- **Заборонена публікація** в адмінський топік `greenbox/admin/override` (`mid=2`) — брокер жорстко блокує запис із кодом **`Not authorized`**.
- **Заборонена підписка** на `greenbox/security/#` — відповідно до політики безпеки Mosquitto, брокер не розкриває структуру топіків на етапі `SUBSCRIBE` (`Granted QoS 1`), але блокує фактичну доставку повідомлень із забороненого топіка (`Denied` у логах брокера).

```text
=== ТЕСТ 3: Порушення правил ACL (sensor_node та чужі топіки) ===
[CONNECT] sensor_node підключився: Success
[PUBLISH mid=1] Відповідь брокера: No matching subscribers
[PUBLISH mid=2] Відповідь брокера: Not authorized
[SUBSCRIBE greenbox/security/#] Відповідь брокера: ['Granted QoS 1']
```

[Скріншот Тестів]

---

## 5. Висновки та оцінка накладних витрат (Overhead)
> **Відповідальний:** Микола (заміри) + спільні висновки команди  
> *Що сюди додати:* порівняльну таблицю «До TLS» vs «Після TLS» та підсумок по роботі.

| Метрика | До впровадження TLS (`1883`) | Після впровадження TLS (`8883`) | Різниця / Overhead |
| :--- | :---: | :---: | :---: |
| **Середня затримка (Latency), мс** | | | |
| **Середній розмір пакета, байт** | | | |
| **Додаткові витрати на Handshake** | — | | |

### Загальні висновки
- Які критичні вразливості усунуто після впровадження PKI, TLS, ACL, перевірки цілісності та захисту MongoDB.
- Чи є накладні витрати на шифрування прийнятними для системи розумної теплиці GreenBox.

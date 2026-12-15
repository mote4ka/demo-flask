# История покупок Instacart

Практическая работа № 4 · Максимов Матвей · ИСТ05/26б

Flask проверяет номер клиента, показывает до десяти частых товаров и передаёт их названия, категории, отделы и частоты в GigaChat. Ответ модели и исходную таблицу можно сравнить на одной странице. Выбор клиента по номеру в этом учебном приложении не подтверждает личность.

[Открыть приложение в Amvera](https://demo-flask-mote4ka23.msk1.amvera.tech/) · [Ноутбук с результатами](rest_api_demo.ipynb) · [Пакет Loginom](loginom/instacart_ws_maksimov.lgp) · [Рефлексия](reflection4.md)

Для проверки в браузере введите **1**, нажмите **Авторизоваться**, затем **Запустить анализ**. Под ответом GigaChat можно раскрыть текст запроса. Чтобы сравнить покупки двух клиентов, нажмите **Сменить клиента** и повторите проверку с номером **2**.

## Запуск

В корне проекта выполните команды для macOS или Linux. При наличии своего `.env` сохраните его.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python app.py
```

По умолчанию в примере указан [порт 5000](http://127.0.0.1:5000/). Если он занят, поменяйте `PORT` в `.env` и откройте адрес из терминала. Введите **1**, нажмите **Авторизоваться**, затем **Запустить анализ**. Под ответом модели можно развернуть промпт.

| Режим | Настройки в `.env` | Что произойдёт |
| --- | --- | --- |
| Учебный пример | `HISTORY_SOURCE=demo` | Локальная тестовая база из [demo.sql](loginom/demo.sql). ID 1 и 2 имеют разные покупки, ID 3 существует без истории. |
| Полная база | `HISTORY_SOURCE=sqlite`, `INSTACART_DB` | Укажите путь к [instacart_db.sqlite из задания](https://cloud.mail.ru/public/CSk2/HHGMfHsyj). Приложение откроет файл только для чтения. |
| Учебный сервер | `HISTORY_SOURCE=loginom`, `LOGINOM_BASE_URL` | Запросы к двум методам опубликованного пакета. В случае ошибки приложение показывает сообщение и сохраняет выбранный источник. |

Для реальных рекомендаций установите `RECOMMENDATION_PROVIDER=gigachat` и добавьте `GIGA_KEY`. Используется GigaChat-2 с проверкой TLS. Файл в `certs/` содержит открытый корневой сертификат и используется только клиентом GigaChat. Для локальной проверки без ключа в режимах SQLite и demo выводится подписанный учебный пример. При подключении к Loginom по умолчанию вызывается GigaChat, а при отсутствии ключа выводится сообщение об ошибке. После изменения настроек перезапустите приложение или ядро ноутбука.

## Опубликованные методы Loginom

[Пакет instacart_ws_maksimov](loginom/instacart_ws_maksimov.lgp) опубликован на учебном сервере. Его адрес уже указан в [образце настроек](.env.example). Для повторения прогона из ноутбука выберите `HISTORY_SOURCE=loginom` и `RECOMMENDATION_PROVIDER=gigachat`, укажите свой `GIGA_KEY` и перезапустите ядро.

| Метод | Что возвращает в `DataSet.Rows` | Запрос |
| --- | --- | --- |
| [CheckUserId](https://edu.loginom.dev/lgi/rest/instacart_ws_maksimov/CheckUserId) | Одну строку с `user_id` и признаком `user_exists` (0 или 1) | [SQL](loginom/CheckUserId.sql) |
| [GetUserHistory](https://edu.loginom.dev/lgi/rest/instacart_ws_maksimov/GetUserHistory) | До десяти товаров с полями `product_name`, `aisle`, `department`, `department_rus` и `order_count` | [SQL](loginom/GetUserHistory.sql) |

Оба метода принимают POST с номером клиента. Для проверки второго клиента замените 1 на 2.

```bash
base=https://edu.loginom.dev/lgi/rest/instacart_ws_maksimov
for method in CheckUserId GetUserHistory; do
  curl --fail-with-body -H 'Content-Type: application/json' -d '{"Variables":{"user_id":1}}' "$base/$method"
done
```

15 декабря 2026 года результаты обоих методов для ID 1, 2, 12, 206209, 206210 и 999999999 совпали с прямыми запросами к полной базе Instacart. Число заказов для каждого товара я дополнительно проверил независимым подсчётом `COUNT(DISTINCT order_id)` по прошлым заказам.

## Проверка

Для тестов без сети выполните `python -m unittest -v`. В ноутбуке выберите ядро проекта, при необходимости установив `ipykernel`. Для повторного запуска выполните все ячейки сверху вниз.

| Проверка на полной базе | Ожидаемый результат |
| --- | --- |
| ID 1 | Из 18 разных товаров показаны 10. У Original Beef Jerky и Soda по 10 заказов. |
| ID 2 | На первом месте Chipotle Beef & Pork Realstick с 9 заказами. |
| ID 999999999 | Клиент не найден, запрос к модели пропускается. |
| Неверный ввод / нет сессии | HTTP 400 / 403 |
| Ошибка источника / ошибка модели | HTTP 502 / таблица и сообщение об ошибке рекомендации |

Выбранный ID хранится в сессии. Для проверки JSON сохраните cookie между запросами. Порт должен совпадать с `PORT`.

```bash
curl -c cookies.txt -d 'user_id=1' http://127.0.0.1:5000/login
curl --fail-with-body -b cookies.txt -X POST http://127.0.0.1:5000/api/history
```

## Публикация

Код опубликован в [mote4ka/demo-flask на GitHub](https://github.com/mote4ka/demo-flask), ветка `master`. Ноутбук и рефлексия лежат в корне. Файлы `.env`, базы данных и локальное окружение исключены из Git.

15 декабря 2026 года я проверил [приложение в Amvera](https://demo-flask-mote4ka23.msk1.amvera.tech/) по HTTPS. Для клиента № 1 все десять строк ответа `/api/history` совпали с результатом запроса к полной SQLite по всем пяти полям. Для клиента № 2 в браузере отобразились десять товаров и рекомендация GigaChat. Для номера 999999999 сервис вернул HTTP 404, после выхода запрос истории вернул HTTP 403.

### Как повторить развёртывание

1. Выполните `sh scripts/prepare_amvera.sh` из корня проекта на macOS или Linux. [Скрипт](scripts/prepare_amvera.sh) выведет путь к новому каталогу с 13 файлами. Выберите все файлы из этого каталога в диалоге загрузки Amvera. При старте контейнера `start_cloud.sh` восстановит каталоги шаблона, стилей, сертификата и SQL. Для развёртывания через Git с готовой структурой каталогов подходит корневой [amvera.yml](amvera.yml).
2. На этапе запуска укажите `HISTORY_SOURCE=loginom`, `LOGINOM_BASE_URL=https://edu.loginom.dev/lgi/rest/instacart_ws_maksimov`, `RECOMMENDATION_PROVIDER=gigachat`, `GIGA_MODEL=GigaChat-2`, `COOKIE_SECURE=1` и `PORT=8000`. Сохраните `GIGA_KEY` и отдельный случайный `SECRET_KEY` как секреты проекта.
3. Проверьте конфигурацию Python 3.12, pip и порт контейнера 8000. Подключите внешний HTTPS-домен, запустите сборку и проверьте контрольные номера из таблицы.

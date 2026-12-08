# Instacart · история покупок

Практическая работа № 4. Flask проверяет ID клиента, показывает до десяти частых товаров и передаёт их в блок рекомендаций. Конфигурация позволяет запустить приложение с учебной SQLite, полной базой Instacart или REST-сервисами Loginom.

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Откройте [127.0.0.1:5000](http://127.0.0.1:5000/). В учебном режиме ID 1 и 2 имеют разные списки, ID 3 существует без покупок, а ID 999 не найден. Учебная рекомендация работает без внешних API. В [ноутбуке](rest_api_demo.ipynb) можно запустить ту же последовательность вызовов отдельно от Flask.

## Loginom и Instacart

SQL для [GetUserHistory](loginom/GetUserHistory.sql) и [CheckUserId](loginom/CheckUserId.sql) лежит рядом с [исходным шаблоном пакета](loginom/instacart_ws_template.lgp). В Loginom нужно открыть копию шаблона, подключить `instacart_db.sqlite`, добавить для каждого запроса целую входную переменную `user_id` и выходную таблицу, затем опубликовать обе подмодели в одном пакете. Для `GetUserHistory` ожидаются поля `product_name`, `aisle`, `department`, `department_rus` и `order_count`. Для `CheckUserId` ожидается одна строка с `user_id` и `user_exists`, включая случай, когда клиента нет.

В `.env` задайте `HISTORY_SOURCE=loginom` и `LOGINOM_BASE_URL=https://edu.loginom.dev/lgi/rest/<имя_пакета>`. Имя пакета видно после публикации в справке REST. Имя отдельного метода добавляется приложением. Если сервер требует HTTP Basic, укажите `LOGINOM_USERNAME` и `LOGINOM_PASSWORD`.

Проверка опубликованного метода с обычным JSON-запросом:

```bash
curl --fail-with-body --json '{"Variables":{"user_id":1}}' \
  'https://edu.loginom.dev/lgi/rest/<имя_пакета>/GetUserHistory'
```

При наличии полной базы можно проверить SQL и Flask напрямую. Задайте `HISTORY_SOURCE=sqlite` и укажите в `INSTACART_DB` путь к файлу SQLite.

## Рекомендации и JSON API

Для GigaChat задайте `RECOMMENDATION_PROVIDER=gigachat` и `GIGA_KEY`. При необходимости добавьте путь к доверенному сертификату в `GIGA_CA_BUNDLE`. Для DeepSeek задайте `RECOMMENDATION_PROVIDER=deepseek` и `DEEPSEEK_API_KEY`. В промпте передаются названия, категории и частота покупок.

Flask сохраняет ID выбранного клиента в сессии. Для проверки JSON используйте один и тот же файл cookie в двух запросах:

```bash
curl -c cookies.txt -d 'user_id=1' http://127.0.0.1:5000/login
curl --fail-with-body -b cookies.txt -X POST http://127.0.0.1:5000/api/history
```

Без сессии API возвращает `403`. При сбое источника возвращает `502`. Если источник отдал историю, а модель недоступна, ответ содержит список товаров и поле `recommendation_error`.

## Публикация в Amvera

1. Опубликуйте проект в отдельном репозитории и передайте его в Amvera. Файл [amvera.yml](amvera.yml) запускает Gunicorn на порту 8000.
2. В переменных среды Amvera задайте постоянный случайный `SECRET_KEY`, `COOKIE_SECURE=1`, параметры Loginom и ключ выбранной модели. Файл `.env` исключён из Git.
3. После сборки и запуска откройте домен приложения и проверьте историю для ID 1 и сообщение для отсутствующего клиента. Укажите адреса приложения и репозитория в [рефлексии](reflection4.md). По методичке приложение должно быть доступно 17 декабря 2026 года.

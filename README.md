# yandex-dzen-poster

Автоматизация входа в Dzen и публикации статей через Selenium (Chrome).

## Настройка

Установить зависимости:

```bash
pip install -r requirements.txt
```

Все данные (логин, пароль, статья) передаются в теле запроса к API. Файлы `.env` и `accounts.json` не используются.

## Запуск

```bash
python main.py
```

или

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

Документация: http://localhost:8000/docs

**POST /post-article** — принять JSON с данными аккаунта и статьи; запустить сессию (логин при необходимости), опубликовать статью. Тело запроса:

```json
{
  "account-id": "uuid-или-id",
  "account-slug": "my-account",
  "login": "user@yandex.ru",
  "password": "...",
  "article_title": "Заголовок",
  "article_text": "Текст статьи."
}
```

`account-id` и `account-slug` необязательны; если заданы, по ним сохраняется **отдельный профиль Chrome** для этого аккаунта. При следующих запросах с тем же `account-slug`/`account-id` сессия Dzen уже залогинена (куки в папке `chrome_dzen_profile_<slug>`), повторный ввод логина не нужен.

В теле запроса можно передать **`headless`: false** — тогда откроется окно Chrome и будет видно, что делает скрипт (удобно для отладки). По умолчанию `headless: true` (браузер в фоне).

### Локальная проверка эндпоинта (отправка JSON)

Создайте `test_payload.json` по образцу `test_payload.json.example` (логин, пароль, заголовок и текст статьи) и отправьте его на API:

```bash
# Терминал 1: запустить API
uvicorn api:app --reload --port 8000

# Терминал 2: отправить тестовый запрос
python scripts/send_test_request.py
```

Или через curl:

```bash
curl -X POST http://localhost:8000/post-article -H "Content-Type: application/json" -d @test_payload.json
```

### Стрим логов с сервера (SSE)

Эндпоинт **POST /post-article/stream** делает то же, что и `/post-article`, но ответ идёт потоком (Server-Sent Events): в реальном времени приходят строки логов, в конце — итог (ok/error). Удобно смотреть, что происходит на сервере.

```bash
python scripts/send_test_request.py --stream
```

В Postman добавлен запрос «Post Article (stream SSE)»; полный поток логов удобнее смотреть через скрипт выше.

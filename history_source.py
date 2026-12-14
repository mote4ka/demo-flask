"""История покупок из Loginom, полной SQLite или локального учебного примера."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
LOGINOM = ROOT / "loginom"
load_dotenv(ROOT / ".env")


class HistoryError(RuntimeError):
    """Источник истории недоступен или вернул данные неожиданного формата."""


def history_source():
    return os.getenv("HISTORY_SOURCE", "demo").strip().lower()


def _dataset_rows(data):
    dataset = data.get("DataSet") if isinstance(data, dict) else None
    if not isinstance(dataset, dict) or not isinstance(dataset.get("Rows"), list):
        raise ValueError("Missing DataSet.Rows")
    rows = dataset["Rows"]
    if all(isinstance(row, dict) for row in rows):
        return [{str(key).lower(): value for key, value in row.items()} for row in rows]

    columns = dataset.get("Columns", [])
    if not isinstance(columns, list) or not columns:
        raise ValueError("Missing DataSet.Columns")
    names = [col.get("Name") if isinstance(col, dict) else col for col in columns]
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("Invalid DataSet.Columns")
    if any(not isinstance(row, list) or len(row) != len(names) for row in rows):
        raise ValueError("Invalid array row")
    return [dict(zip((name.lower() for name in names), row)) for row in rows]


def _loginom_rows(method, user_id, loginom_url=None):
    base_url = os.getenv("LOGINOM_BASE_URL", "").rstrip("/")
    url = loginom_url or f"{base_url}/{method}"
    if not url.startswith(("https://", "http://")):
        raise HistoryError("Укажите адрес пакета Loginom в LOGINOM_BASE_URL.")
    username = os.getenv("LOGINOM_USERNAME")
    password = os.getenv("LOGINOM_PASSWORD")
    if bool(username) != bool(password):
        raise HistoryError("Для входа в Loginom укажите и логин, и пароль.")
    if username and not url.startswith("https://"):
        raise HistoryError("Для Loginom с логином и паролем нужен HTTPS.")
    try:
        response = requests.post(
            url,
            json={"Variables": {"user_id": user_id}},
            auth=(username, password) if username else None,
            timeout=(5, 25),
            verify=os.getenv("LOGINOM_CA_BUNDLE") or True,
            allow_redirects=False,
        )
        response.raise_for_status()
        return _dataset_rows(response.json())
    except (requests.RequestException, OSError, TypeError, ValueError) as error:
        raise HistoryError(f"Сервис Loginom {method} недоступен или вернул неожиданный ответ.") from error


def _query(method, user_id, loginom_url=None):
    source = history_source()
    if source == "loginom":
        return _loginom_rows(method, user_id, loginom_url)
    if source not in {"demo", "sqlite"}:
        raise HistoryError("Допустимые источники истории — demo, sqlite и loginom.")

    database = ROOT / os.getenv("INSTACART_DB", "loginom/data/instacart_db.sqlite")
    target = ":memory:" if source == "demo" else f"{database.as_uri()}?mode=ro"
    try:
        with closing(sqlite3.connect(target, uri=source == "sqlite")) as connection:
            connection.row_factory = sqlite3.Row
            if source == "demo":
                connection.executescript((LOGINOM / "demo.sql").read_text(encoding="utf-8"))
            sql = (LOGINOM / f"{method}.sql").read_text(encoding="utf-8")
            return [dict(row) for row in connection.execute(sql, {"user_id": user_id})]
    except (sqlite3.Error, OSError) as error:
        raise HistoryError("Проверьте путь к SQLite и наличие таблиц Instacart.") from error


def check_user_id(user_id):
    rows = _query("CheckUserId", user_id)
    if len(rows) != 1 or str(rows[0].get("user_id")) != str(user_id):
        raise HistoryError("CheckUserId вернул результат для другого клиента или пустой ответ.")
    value = str(rows[0].get("user_exists")).lower()
    if value not in {"0", "1", "true", "false"}:
        raise HistoryError("У ответа CheckUserId отсутствует признак user_exists.")
    return value in {"1", "true"}


def get_user_history(user_id, *, loginom_url=None):
    products = []
    for row in _query("GetUserHistory", user_id, loginom_url)[:10]:
        try:
            name = row["product_name"]
            count = row["order_count"]
            if not isinstance(name, str) or not name.strip() or isinstance(count, bool):
                raise ValueError("Invalid product data")
            count = int(count)
            if count <= 0:
                raise ValueError("Invalid count")
            products.append({
                "product_name": name,
                "aisle": row.get("aisle") or "—",
                "department": row.get("department") or "—",
                "department_rus": row.get("department_rus") or "—",
                "order_count": count,
            })
        except (TypeError, ValueError, KeyError) as error:
            raise HistoryError("GetUserHistory вернул товар с неверным форматом.") from error
    return products

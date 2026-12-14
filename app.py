import os
import re
import secrets
from importlib import import_module

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from recommendation import RecommendationError, build_prompt, recommendation_provider
from history_source import HistoryError, check_user_id, history_source

rules = import_module("business-rules")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE") == "1",
    MAX_CONTENT_LENGTH=16_384,
)


def render_page(status=200, **details):
    return render_template(
        "index.html",
        user_id=session.get("user_id"),
        data_source=history_source(),
        provider=recommendation_provider(),
        **details,
    ), status


def history_result(user_id):
    products = rules.get_user_history(user_id)
    products_text = rules.build_products_text(products)
    result = {
        "user_id": user_id,
        "products": products,
        "prompt_text": None,
        "recommendation": None,
        "recommendation_error": None,
        "recommendation_provider": recommendation_provider(),
        "history_source": history_source(),
    }
    if products:
        try:
            result["prompt_text"], result["recommendation"] = rules.ask_gigachat(user_id, products_text)
        except RecommendationError as error:
            result["prompt_text"] = build_prompt(products_text)
            result["recommendation_error"] = str(error)
    return result


@app.get("/")
def index():
    return render_page()


@app.post("/login")
def login():
    session.clear()
    raw_id = request.form.get("user_id", "").strip()
    if not re.fullmatch(r"[0-9]{1,19}", raw_id):
        return render_page(400, error="Введите целый положительный ID клиента.")
    user_id = int(raw_id)
    if not 0 < user_id <= 2**63 - 1:
        return render_page(400, error="ID клиента вне допустимого диапазона.")
    try:
        if not check_user_id(user_id):
            return render_page(404, error=f"Клиент с ID {user_id} не найден.")
    except HistoryError as error:
        return render_page(502, error=str(error))
    session["user_id"] = user_id
    return redirect(url_for("index"), code=303)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"), code=303)


@app.post("/history")
def history():
    user_id = session.get("user_id")
    if user_id is None:
        return render_page(403, error="Сначала выберите клиента по ID.")
    try:
        return render_page(result=history_result(user_id))
    except HistoryError as error:
        return render_page(502, error=str(error))


@app.post("/api/history")
def api_history():
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify(error="Сначала выберите клиента по ID через /login."), 403
    try:
        return jsonify(history_result(user_id))
    except HistoryError as error:
        return jsonify(error=str(error)), 502


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))

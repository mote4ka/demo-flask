"""Параметры и формат ответа для приложения и ноутбука."""

import os


class RecommendationError(RuntimeError):
    """Провайдер рекомендаций не смог вернуть осмысленный ответ."""


def recommendation_provider():
    selected = os.getenv("RECOMMENDATION_PROVIDER", "").strip().lower()
    if selected:
        return selected
    if os.getenv("GIGA_KEY") or os.getenv("GIGAKEY") or os.getenv("HISTORY_SOURCE") == "loginom":
        return "gigachat"
    return "demo"


def build_prompt(products_text):
    return f"Частые покупки клиента:\n{products_text}\n\nЧто можно добавить в корзину?"

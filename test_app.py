"""Офлайн-проверки. Секреты, сеть и полная SQLite не требуются."""

import os
import unittest
from unittest.mock import patch, Mock

from app import app, rules, RecommendationError
from history_source import HistoryError, check_user_id, get_user_history


def response(rows, columns=None):
    reply = Mock()
    reply.json.return_value = {"DataSet": {"Rows": rows, "Columns": columns or []}}
    return reply


class InstacartTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "HISTORY_SOURCE": "demo", "RECOMMENDATION_PROVIDER": "demo",
            "LOGINOM_BASE_URL": "https://example.org/lgi/rest/test",
            "LOGINOM_USERNAME": "", "LOGINOM_PASSWORD": "",
        })
        env.start()
        self.addCleanup(env.stop)
        url = patch.object(rules, "LOGINOM_URL", os.environ["LOGINOM_BASE_URL"] + "/GetUserHistory")
        url.start()
        self.addCleanup(url.stop)
        self.client = app.test_client()

    def login(self, value):
        return self.client.post("/login", data={"user_id": value})

    def test_validate_id(self):
        for value in ("", "0", "-1", "1.5", "а", "1 OR 1=1", str(2**63)):
            with self.subTest(value=value):
                self.assertEqual(self.login(value).status_code, 400)
        self.assertEqual(self.login("999999999").status_code, 404)
        for route in ("/history", "/api/history"):
            self.assertEqual(self.client.post(route).status_code, 403)

    def test_history_and_logout(self):
        self.assertEqual(self.login("1").status_code, 303)
        result = self.client.post("/api/history").get_json()
        self.assertEqual(result["user_id"], 1)
        self.assertEqual(len(result["products"]), 10)
        self.assertEqual([x["order_count"] for x in result["products"]], [10,10,9,8,3,3,2,2,2,2])
        self.assertIn("Original Beef Jerky", result["prompt_text"])
        self.assertIn("Original Beef Jerky", self.client.post("/history").get_data(as_text=True))
        self.client.post("/logout")
        self.assertEqual(self.client.post("/api/history").status_code, 403)
        self.login("2")
        self.assertEqual(len(self.client.post("/api/history").get_json()["products"]), 2)
        self.login("999999999")
        self.assertEqual(self.client.post("/api/history").status_code, 403)

    def test_empty_history(self):
        self.login("3")
        with patch.object(rules, "ask_gigachat") as ask:
            response = self.client.post("/api/history").get_json()
            self.assertEqual(response["products"], [])
            self.assertIsNone(response["recommendation"])
            ask.assert_not_called()

    def test_analysis_template(self):
        self.login("1")
        html = self.client.post("/history").get_data(as_text=True)
        self.assertEqual(html.count('<th scope="row">'), 10)
        for field in ("Original Beef Jerky", "popcorn jerky", "snacks", "снэки", "Заказы"):
            self.assertIn(field, html)

    def test_gigachat_prompt_and_missing_key(self):
        self.login("1")
        os.environ["RECOMMENDATION_PROVIDER"] = "gigachat"
        with patch.object(rules, "GIGAKEY", None):
            data = self.client.post("/api/history").get_json()
        self.assertIn("GIGA_KEY", data["recommendation_error"])
        self.assertEqual(data["prompt_text"].count("заказов:"), 10)
        self.assertNotIn("user_id", data["prompt_text"])
        self.assertIsNone(data["recommendation"])

    def test_gigachat_unavailable(self):
        self.login("1")
        os.environ["RECOMMENDATION_PROVIDER"] = "gigachat"
        with patch.object(rules, "ask_gigachat", side_effect=RecommendationError("Нет ответа")):
            data = self.client.post("/api/history").get_json()
            self.assertEqual(data["recommendation_error"], "Нет ответа")
            self.assertEqual(len(data["products"]), 10)
            self.assertIsNone(data["recommendation"])

    @patch("history_source.requests.post")
    def test_loginom_protocol(self, post):
        os.environ["HISTORY_SOURCE"] = "loginom"
        post.side_effect = [
            response([{"user_id": 12, "user_exists": 1}]),
            response([["Яблоки", 4]], [{"Name": "product_name"}, {"Name": "order_count"}]),
        ]
        self.assertEqual(self.login("12").status_code, 303)
        data = self.client.post("/api/history").get_json()
        self.assertEqual(data["products"][0]["product_name"], "Яблоки")
        self.assertEqual(data["history_source"], "loginom")
        self.assertEqual(post.call_count, 2)
        for call, method in zip(post.call_args_list, ["CheckUserId", "GetUserHistory"]):
            self.assertTrue(call.args[0].endswith("/" + method))
            self.assertEqual(call.kwargs["json"], {"Variables": {"user_id": 12}})

    @patch("history_source.requests.post")
    def test_loginom_missing_user_and_invalid_data(self, post):
        os.environ["HISTORY_SOURCE"] = "loginom"
        post.return_value = response([{"user_id": 12, "user_exists": 0}])
        self.assertEqual(self.login("12").status_code, 404)
        self.assertEqual(post.call_count, 1)
        with self.assertRaises(HistoryError):
            check_user_id(13)
        post.return_value = response([{"product_name": "A", "order_count": -1}])
        with self.assertRaises(HistoryError):
            get_user_history(12)
        post.return_value.json.return_value = {"Error": "Ошибка"}
        self.assertEqual(self.login("1").status_code, 502)


if __name__ == "__main__":
    unittest.main()

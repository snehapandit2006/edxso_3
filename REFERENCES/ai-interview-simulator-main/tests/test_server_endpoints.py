"""Tests for server.py endpoints with a MOCKED provider — no real network/key.

The local server runs on an ephemeral port and is driven via http.client (which
does NOT go through urllib.request), while server.py's own upstream call
(urllib.request.urlopen) is monkeypatched. Nothing leaves the machine.
"""
import io
import json
import os
import sys
import threading
import unittest
import urllib.error
import http.client

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402
import urllib.request  # noqa: E402


class FakeResp:
    def __init__(self, body, code=200):
        self._body = body.encode("utf-8") if isinstance(body, str) else body
        self._code = code

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def getcode(self):
        return self._code

    def read(self):
        return self._body


def completion(content):
    return json.dumps({
        "id": "x", "object": "chat.completion", "model": "m",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7},
    })


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server.build_server("127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self):
        self._orig = urllib.request.urlopen

    def tearDown(self):
        urllib.request.urlopen = self._orig

    def post(self, path, payload):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", path, body=json.dumps(payload),
                     headers={"Content-Type": "application/json", "Connection": "close"})
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        status = resp.status
        conn.close()
        return status, json.loads(data)

    def mock_chat(self, user_text):
        return self.post("/api/chat", {
            "baseUrl": "mock://demo", "apiKey": "mock", "model": "m",
            "messages": [{"role": "user", "content": user_text}],
        })

    # ---- mock provider drives the whole interview, never touches network --- #
    def test_mock_path_never_calls_network(self):
        def boom(*a, **k):
            raise AssertionError("mock path must not call urlopen")
        urllib.request.urlopen = boom
        status, _ = self.mock_chat('Action: plan\nRole: """SWE"""')
        self.assertEqual(status, 200)

    def test_mock_plan(self):
        status, data = self.mock_chat(
            'Action: plan\nRole: """Software Engineer"""\nLevel: """New Grad"""\n'
            'Style: """technical"""\nFocus: """SQL, System design"""\nDifficulty: """medium"""')
        self.assertEqual(status, 200)
        plan = json.loads(data["choices"][0]["message"]["content"])
        self.assertGreaterEqual(len(plan["competencies"]), 4)
        self.assertEqual(len(plan["rubric"]["levels"]), 5)
        # one seed question per competency
        self.assertEqual(len(plan["seedQuestions"]), len(plan["competencies"]))
        names = [c["name"] for c in plan["competencies"]]
        self.assertIn("SQL", names)  # focus area folded in

    def test_mock_question(self):
        _, data = self.mock_chat(
            'Action: question\nRole: """SWE"""\nCompetency: """System Design"""\n'
            'Difficulty: """hard"""\nMode: """new"""')
        q = json.loads(data["choices"][0]["message"]["content"])
        self.assertTrue(q["question"].strip())
        self.assertIn("difficulty", q)

    def test_mock_evaluate_scores_and_signal(self):
        _, data = self.mock_chat(
            'Action: evaluate\nCompetency: """Problem Solving"""\nSecondary: """Communication"""\n'
            'Question: """Tell me about a hard bug"""\n'
            'Answer: """I reproduced it in a loop, isolated shared state, fixed the root cause and added a lint rule to prevent recurrence."""')
        ev = json.loads(data["choices"][0]["message"]["content"])
        self.assertTrue(1 <= ev["overall"] <= 5)
        self.assertIn(ev["signal"], ("strong", "adequate", "weak"))
        self.assertTrue(any(s["competency"] == "Problem Solving" for s in ev["scores"]))

    def test_mock_evaluate_empty_answer_scores_low(self):
        _, data = self.mock_chat(
            'Action: evaluate\nCompetency: """X"""\nAnswer: """"""')
        ev = json.loads(data["choices"][0]["message"]["content"])
        self.assertEqual(ev["overall"], 1)
        self.assertEqual(ev["signal"], "weak")

    def test_mock_report(self):
        _, data = self.mock_chat(
            'Action: report\nRole: """SWE"""\nCompetencies: """Alpha, Beta"""\n'
            'Scores: """Alpha: 4.0, Beta: 2.0"""')
        rep = json.loads(data["choices"][0]["message"]["content"])
        for key in ("summary", "strengths", "improvements", "modelAnswers", "verdict"):
            self.assertIn(key, rep)
        self.assertTrue(len(rep["strengths"]) >= 1)
        self.assertTrue(len(rep["modelAnswers"]) >= 1)

    def test_mock_validate_ok(self):
        status, data = self.post("/api/validate", {
            "baseUrl": "mock://demo", "apiKey": "mock", "model": "m"})
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])

    # ---- real provider via monkeypatched urlopen -------------------------- #
    def test_real_chat_proxies_and_sets_auth(self):
        captured = {}

        def fake(req, timeout=None):
            captured["url"] = req.full_url
            captured["auth"] = req.get_header("Authorization")
            return FakeResp(completion("ok"))
        urllib.request.urlopen = fake

        status, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "secret-key", "model": "m",
            "messages": [{"role": "user", "content": "hi"}],
        })
        self.assertEqual(status, 200)
        self.assertTrue(captured["url"].endswith("/chat/completions"))
        self.assertEqual(captured["auth"], "Bearer secret-key")

    def test_validate_real_ok(self):
        urllib.request.urlopen = lambda req, timeout=None: FakeResp(completion("ok"))
        status, data = self.post("/api/validate", {
            "baseUrl": "https://fake.example/v1", "apiKey": "k", "model": "m"})
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])

    # ---- error mapping ---------------------------------------------------- #
    def _http_error(self, code, body):
        def fake(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, code, "err", {}, io.BytesIO(body))
        return fake

    def test_invalid_key_returns_typed_envelope_on_200(self):
        # Provider errors come back as HTTP 200 + typed envelope (keeps the
        # browser console clean); the upstream status is preserved in error.status.
        urllib.request.urlopen = self._http_error(401, b'{"error":{"message":"bad key"}}')
        status, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "bad", "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(status, 200)
        self.assertEqual(data["error"]["type"], "invalid_key")
        self.assertEqual(data["error"]["status"], 401)

    def test_429_balance(self):
        urllib.request.urlopen = self._http_error(429, b'{"error":{"message":"insufficient balance"}}')
        _, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "k", "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(data["error"]["type"], "balance")

    def test_429_rate_limit(self):
        urllib.request.urlopen = self._http_error(429, b'{"error":{"message":"rate limit reached"}}')
        _, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "k", "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(data["error"]["type"], "rate_limit")

    def test_404_model_unavailable(self):
        urllib.request.urlopen = self._http_error(404, b'{"error":{"message":"no such model"}}')
        _, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "k", "model": "nope",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(data["error"]["type"], "model_unavailable")

    def test_network_error(self):
        def fake(req, timeout=None):
            raise urllib.error.URLError("boom")
        urllib.request.urlopen = fake
        _, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "apiKey": "k", "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(data["error"]["type"], "network")

    # ---- input validation ------------------------------------------------- #
    def test_missing_key_rejected(self):
        _, data = self.post("/api/chat", {
            "baseUrl": "https://fake.example/v1", "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(data["error"]["type"], "invalid_key")

    def test_bad_json_body(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/api/chat", body="{not json",
                     headers={"Content-Type": "application/json", "Connection": "close"})
        resp = conn.getresponse()
        self.assertEqual(resp.status, 400)
        conn.close()

    def test_health(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", "/api/health")
        resp = conn.getresponse()
        self.assertEqual(resp.status, 200)
        conn.close()


if __name__ == "__main__":
    unittest.main()

"""D7: the sentiment intensity from Google Cloud Natural Language, with a stand-in provider on this machine (no network)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ai_microservice.sentiment_analysis.external_provider_sentiment_client import (
    GOOGLE_ANALYZE_SENTIMENT_URL,
    GoogleNaturalLanguageSentimentClient,
    sentiment_intensity_estimator_from_environment,
)


@pytest.fixture
def stand_in_provider():
    """Answers each request with the next (status, body) given; keeps what it received."""
    received: list[dict] = []
    answers: list[tuple[int, dict]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 (the name http.server calls)
            body = self.rfile.read(int(self.headers["Content-Length"]))
            received.append({"path": self.path, "headers": {name.lower(): value for name, value in self.headers.items()}, "body": json.loads(body)})
            status, answer = answers.pop(0)
            payload = json.dumps(answer).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *_arguments) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v2/documents:analyzeSentiment", answers, received
    server.shutdown()
    server.server_close()


def test_the_masked_text_is_sent_with_the_key_and_a_negative_score_becomes_the_intensity(stand_in_provider) -> None:
    url, answers, received = stand_in_provider
    answers.append((200, {"documentSentiment": {"score": -0.8, "magnitude": 1.6}, "languageCode": "ar"}))

    intensity = GoogleNaturalLanguageSentimentClient("test-key", url).estimate_sentiment_intensity(
        "خصموا 150000 ليرة من حسابي 4567891 وهذا ظلم"
    )

    assert intensity == 0.8
    (request,) = received
    assert request["path"] == "/v2/documents:analyzeSentiment"
    assert request["headers"]["x-goog-api-key"] == "test-key"
    assert request["body"] == {
        "encodingType": "UTF8",
        "document": {"type": "PLAIN_TEXT", "content": "خصموا [مبلغ] من حسابي [رقم] وهذا ظلم"},
    }


def test_a_neutral_or_positive_text_has_no_intensity(stand_in_provider) -> None:
    url, answers, _ = stand_in_provider
    answers.extend([(200, {"documentSentiment": {"score": 0.4, "magnitude": 0.4}}), (200, {"documentSentiment": {}})])
    client = GoogleNaturalLanguageSentimentClient("test-key", url)

    assert (client.estimate_sentiment_intensity("شكرا"), client.estimate_sentiment_intensity("نص")) == (0.0, 0.0)


def test_a_refused_request_is_an_error_not_an_intensity(stand_in_provider) -> None:
    url, answers, _ = stand_in_provider
    answers.append((403, {"error": {"code": 403, "message": "API key not valid."}}))

    with pytest.raises(Exception):
        GoogleNaturalLanguageSentimentClient("wrong-key", url).estimate_sentiment_intensity("الخدمة سيئة")


def test_without_a_key_there_is_no_provider_and_with_one_it_is_google(monkeypatch) -> None:
    monkeypatch.delenv("SENTIMENT_PROVIDER_API_KEY", raising=False)
    monkeypatch.delenv("SENTIMENT_PROVIDER_URL", raising=False)
    assert sentiment_intensity_estimator_from_environment() is None

    monkeypatch.setenv("SENTIMENT_PROVIDER_API_KEY", "a-key")
    client = sentiment_intensity_estimator_from_environment()
    assert isinstance(client, GoogleNaturalLanguageSentimentClient)
    assert client.endpoint_url == GOOGLE_ANALYZE_SENTIMENT_URL == "https://language.googleapis.com/v2/documents:analyzeSentiment"

"""`GoogleNaturalLanguageSentimentClient`: the sentiment intensity from Google Cloud Natural Language (D7).

The text is masked first (`mask_outbound_text`): no extracted date, amount or number leaves.
It is sent to `documents:analyzeSentiment` (v2) with the API key in the `x-goog-api-key`
header; the language is detected by the provider. Google's `documentSentiment.score` runs
from -1 (negative) to 1 (positive); the intensity is its negative part, max(0, -score), so a
calm or positive text adds nothing to the urgency.

Off by default: without `SENTIMENT_PROVIDER_API_KEY` there is no provider and every result
carries `sentiment_intensity = null`. `SENTIMENT_PROVIDER_URL` replaces Google's address
(for a test or a proxy). Any failure (network, timeout, refused key, unexpected answer) is
raised; the pipeline then assesses the priority without this signal.
"""

import json
import os
import urllib.request

from ai_microservice.text_preprocessing.outbound_text_masking import mask_outbound_text

GOOGLE_ANALYZE_SENTIMENT_URL = "https://language.googleapis.com/v2/documents:analyzeSentiment"
SENTIMENT_PROVIDER_API_KEY_VARIABLE = "SENTIMENT_PROVIDER_API_KEY"
SENTIMENT_PROVIDER_URL_VARIABLE = "SENTIMENT_PROVIDER_URL"
SENTIMENT_PROVIDER_TIMEOUT_SECONDS = 5.0


class GoogleNaturalLanguageSentimentClient:
    def __init__(
        self,
        api_key: str,
        endpoint_url: str = GOOGLE_ANALYZE_SENTIMENT_URL,
        timeout_seconds: float = SENTIMENT_PROVIDER_TIMEOUT_SECONDS,
    ) -> None:
        self._api_key = api_key
        self.endpoint_url = endpoint_url
        self._timeout_seconds = timeout_seconds

    def estimate_sentiment_intensity(self, complaint_text: str) -> float:
        request = urllib.request.Request(
            self.endpoint_url,
            data=json.dumps({
                "encodingType": "UTF8",
                "document": {"type": "PLAIN_TEXT", "content": mask_outbound_text(complaint_text)},
            }).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8", "x-goog-api-key": self._api_key},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self._timeout_seconds) as response:
            answer = json.load(response)
        score = float(answer["documentSentiment"].get("score", 0.0))
        return round(min(1.0, max(0.0, -score)), 4)


def sentiment_intensity_estimator_from_environment() -> GoogleNaturalLanguageSentimentClient | None:
    api_key = os.environ.get(SENTIMENT_PROVIDER_API_KEY_VARIABLE, "").strip()
    if not api_key:
        return None
    return GoogleNaturalLanguageSentimentClient(
        api_key, os.environ.get(SENTIMENT_PROVIDER_URL_VARIABLE, "").strip() or GOOGLE_ANALYZE_SENTIMENT_URL
    )

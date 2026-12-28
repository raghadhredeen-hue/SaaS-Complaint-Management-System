"""`SentimentIntensityEstimator`: the one function the analysis needs from a sentiment provider (D7, ISP)."""

from typing import Protocol


class SentimentIntensityEstimator(Protocol):
    def estimate_sentiment_intensity(self, complaint_text: str) -> float:
        """How negative the complaint reads, from 0 (calm) to 1; raises when the provider cannot answer."""
        ...

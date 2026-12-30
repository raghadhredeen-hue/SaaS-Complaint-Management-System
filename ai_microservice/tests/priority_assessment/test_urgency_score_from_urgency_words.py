from ai_microservice.priority_assessment.urgency_indicator_extraction import UrgencyScoreEstimator
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text

estimator = UrgencyScoreEstimator(normalize_arabic_text)


def _score(text: str) -> float:
    return estimator.estimate_urgency_score(normalize_arabic_text(text))


def test_calm_complaint_has_no_urgency() -> None:
    assert _score("أرغب في تغيير عنوان الفاتورة") == 0.0


def test_one_strong_word_with_a_proclitic_is_enough_for_high_urgency() -> None:
    assert _score("شممت رائحة بالحريق قرب العداد") >= 0.7


def test_weak_signals_add_up_without_passing_one() -> None:
    weak, stronger = _score("الخدمة متوقفة"), _score("الخدمة متوقفة منذ أسبوع وهذا عاجل")

    assert 0 < weak < stronger <= 1.0


def test_the_sentiment_intensity_joins_as_one_more_signal() -> None:
    """D7: an intensity of 0.5 counts like one more word of weight 0.5; without it the words alone decide."""
    calm, weak = normalize_arabic_text("أرغب في تغيير عنوان الفاتورة"), normalize_arabic_text("الخدمة متوقفة")
    weak_alone = estimator.estimate_urgency_score(weak)

    assert estimator.estimate_urgency_score(calm, sentiment_intensity=0.5) == 0.5
    assert estimator.estimate_urgency_score(weak, sentiment_intensity=0.5) == round(1 - (1 - weak_alone) * 0.5, 4)
    assert estimator.estimate_urgency_score(weak, sentiment_intensity=None) == weak_alone

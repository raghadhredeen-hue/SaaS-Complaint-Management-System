"""Words that signal urgency in a complaint, with their weight (FR-13). Arabic first; English for bilingual tenants.

Written as people type them, masculine and feminine forms both listed (no suffix stripping); `urgency_indicator_extraction.py` normalizes them
with the same normalizer as the complaint text. Tenant-specific words do not go
here: a tenant admin adds them as trigger keywords of a priority level (ADR-016).
"""

URGENCY_INDICATOR_WEIGHTS: dict[str, float] = {
    "عاجل": 0.5, "طارئ": 0.6, "فورا": 0.4, "حالا": 0.3, "خطر": 0.6, "خطير": 0.5,
    "حريق": 0.8, "إصابة": 0.8, "تسرب": 0.6, "انفجار": 0.9, "اختناق": 0.9, "نزيف": 0.9,
    "تهديد": 0.6, "احتيال": 0.6, "سرقة": 0.6, "انقطاع": 0.4,
    "مقطوع": 0.4, "مقطوعة": 0.4, "متوقف": 0.3, "متوقفة": 0.3, "خطيرة": 0.5,
    "منذ": 0.1, "مرة": 0.1, "أسبوع": 0.2, "شهر": 0.2, "مستعجل": 0.5,
    "urgent": 0.5, "emergency": 0.6, "immediately": 0.4, "danger": 0.6, "fire": 0.8, "injury": 0.8,
    "fraud": 0.6, "outage": 0.4,
}

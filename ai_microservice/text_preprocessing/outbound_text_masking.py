"""`mask_outbound_text`: the text that leaves for the sentiment provider, without the details extracted from it (D7).

Every date, amount and number that pattern extraction finds (FR-40, the same rules) is replaced
by its kind, so the provider still reads the sentence but never the customer's account, phone,
amount or date. Everything else stays as written.
"""

from message_broker import ExtractedComplaintDetailKind

from ai_microservice.pattern_extraction.complaint_detail_extraction import complaint_detail_spans

MASK_BY_DETAIL_KIND: dict[ExtractedComplaintDetailKind, str] = {
    "date": "[تاريخ]",
    "amount": "[مبلغ]",
    "number": "[رقم]",
}


def mask_outbound_text(text: str) -> str:
    masked_parts: list[str] = []
    position = 0
    for start, end, kind in complaint_detail_spans(text):
        masked_parts.append(text[position:start])
        masked_parts.append(MASK_BY_DETAIL_KIND[kind])
        position = end
    masked_parts.append(text[position:])
    return "".join(masked_parts)

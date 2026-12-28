"""The Dead-letter queue (ADR-004, D10): the one queue that receives the rejected messages of both FIFO queues.

`complaint_created` and `ai_analysis_completed` send a message here when its handler rejects it, so a broken
message never blocks the messages behind it (`messaging_topology_declaration.py` binds them here).
"""

from pydantic import BaseModel

DEAD_LETTER_QUEUE_NAME = "dead_letter"


def dead_letter_queue_name_for(_event_type: type[BaseModel]) -> str:
    return DEAD_LETTER_QUEUE_NAME

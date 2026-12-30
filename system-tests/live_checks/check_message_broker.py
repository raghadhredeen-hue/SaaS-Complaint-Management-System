"""Complaints through RabbitMQ: a south-bank customer submits two complaints; they go to the AI Microservice and its
result comes back to the Core Service. Needs the Core Service in "broker" mode, the AI Microservice and the result
consumer (run_live_checks.py starts them when MESSAGE_BROKER_URL is set). Usage: python check_message_broker.py
"""

import os
import time

import pika
from sqlalchemy import text

from live_check_common import CheckResults, access_token, call, postgresql_engine

results = CheckResults("message broker")
token = access_token("customer@south-bank.test", "demo-password-2", tenant="south-bank")
QUEUES = ("complaint_created", "ai_analysis_completed", "dead_letter")


def analysed_complaint(reference_number: str):
    """The stored department and priority once the AI result came back, or None after 60 s."""
    engine = postgresql_engine("tenant_south_bank")
    try:
        for _ in range(60):
            with engine.connect() as connection:
                row = connection.execute(text(
                    "SELECT d.name_en AS department, p.name_en AS priority, c.department_routing_state::text AS routing, "
                    "c.priority_assignment_state::text AS priority_state FROM complaints c "
                    "LEFT JOIN departments d ON d.department_id = c.department_id "
                    "LEFT JOIN priority_levels p ON p.priority_level_id = c.priority_level_id "
                    "WHERE c.reference_number = :reference"
                ), {"reference": reference_number}).mappings().first()
            if row is not None and "awaiting_analysis" not in (row["routing"], row["priority_state"]):
                return dict(row)
            time.sleep(1)
        return None
    finally:
        engine.dispose()


def submitted_and_analysed(body: dict):
    def run() -> None:
        status, submitted = call("POST", "/api/v1/complaints", {**body, "form_answers": {}}, token=token, tenant="south-bank")
        assert status == 201, (status, submitted)
        stored = analysed_complaint(submitted["reference_number"])
        assert stored is not None, f"no AI result for {submitted['reference_number']} within 60 s"
        print("   ", submitted["reference_number"], stored, flush=True)
    return run


results.run("a complaint about a card payment goes through RabbitMQ and comes back analysed", submitted_and_analysed({
    "complaint_title": "عملية لم تكتمل",
    "complaint_description": "حاولت الدفع بالبطاقة في المتجر ولم تكتمل العملية لكن المبلغ خصم من حسابي",
}))
results.run("a complaint about a transfer goes through RabbitMQ and comes back analysed", submitted_and_analysed({
    "complaint_title": "حوالة متأخرة",
    "complaint_description": "أرسلت حوالة إلى مستفيد في بنك آخر منذ أسبوع ولم تصل حتى الآن",
}))


def queues_empty_and_no_dead_letter() -> None:
    connection = pika.BlockingConnection(pika.URLParameters(os.environ["MESSAGE_BROKER_URL"]))
    try:
        channel = connection.channel()
        counts = {name: channel.queue_declare(queue=name, passive=True).method.message_count for name in QUEUES}
    finally:
        connection.close()
    print("   ", counts, flush=True)
    assert all(count == 0 for count in counts.values()), counts


results.run("the queues are empty and nothing went to dead_letter", queues_empty_and_no_dead_letter)
results.finish()

"""FR-18: the staff write internal comments; only the author changes or deletes one, within 15 minutes."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    InternalCommentChangeNotAllowed,
    InternalCommentChangeWindowClosed,
    InternalCommentNotFound,
)
from core_service.complaint_lifecycle.complaint_domain_events import (
    InternalCommentDeleted,
    InternalCommentPosted,
    InternalCommentRevised,
)
from core_service.complaint_lifecycle.internal_comment import INTERNAL_COMMENT_CHANGE_WINDOW
from core_service.complaint_lifecycle.internal_comment_posting import InternalCommentPosting
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_internal_comment_and_escalation_repositories import (
    InMemoryInternalCommentRepository,
)

WRITTEN_AT = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = WRITTEN_AT

    def __call__(self) -> datetime:
        return self.now


class Setting:
    def __init__(self) -> None:
        self.comments = InMemoryInternalCommentRepository()
        self.clock = Clock()
        self.events: list[object] = []
        subscriptions = DomainEventSubscriptions()
        for event_type in (InternalCommentPosted, InternalCommentRevised, InternalCommentDeleted):
            subscriptions.subscribe_in_transaction(event_type, self.events.append)
        self.posting = InternalCommentPosting(
            self.comments, self.comments, DomainEventDispatcher(subscriptions), self.clock
        )
        self.complaint_id = uuid4()
        self.author_id = uuid4()


@pytest.fixture
def setting() -> Setting:
    return Setting()


def test_a_posted_comment_is_listed_with_its_author_and_dispatches_its_event(setting) -> None:
    comment = setting.posting.post_internal_comment(setting.complaint_id, setting.author_id, "اتصلت بالزبون")

    assert setting.posting.list_internal_comments(setting.complaint_id) == [comment]
    assert (comment.written_by_account_id, comment.written_at, comment.edited_at) == (setting.author_id, WRITTEN_AT, None)
    assert comment.change_window_ends_at() == WRITTEN_AT + timedelta(minutes=15)
    assert setting.events == [InternalCommentPosted(setting.complaint_id, comment.internal_comment_id, setting.author_id)]


def test_the_author_revises_the_comment_inside_the_window_and_the_old_text_goes_to_the_event(setting) -> None:
    comment = setting.posting.post_internal_comment(setting.complaint_id, setting.author_id, "نص أول")
    setting.clock.now = WRITTEN_AT + INTERNAL_COMMENT_CHANGE_WINDOW

    revised = setting.posting.revise_internal_comment(
        setting.complaint_id, comment.internal_comment_id, setting.author_id, "نص معدل"
    )

    assert (revised.comment_text, revised.edited_at) == ("نص معدل", setting.clock.now)
    assert setting.posting.list_internal_comments(setting.complaint_id) == [revised]
    assert setting.events[-1] == InternalCommentRevised(
        setting.complaint_id, comment.internal_comment_id, setting.author_id, "نص أول"
    )


def test_the_author_deletes_the_comment_inside_the_window(setting) -> None:
    comment = setting.posting.post_internal_comment(setting.complaint_id, setting.author_id, "سيحذف")

    setting.posting.delete_internal_comment(setting.complaint_id, comment.internal_comment_id, setting.author_id)

    assert setting.posting.list_internal_comments(setting.complaint_id) == []
    assert setting.events[-1] == InternalCommentDeleted(
        setting.complaint_id, comment.internal_comment_id, setting.author_id, "سيحذف"
    )


@pytest.mark.parametrize("change", ["revise", "delete"])
def test_after_the_window_the_comment_stays_as_written(setting, change) -> None:
    comment = setting.posting.post_internal_comment(setting.complaint_id, setting.author_id, "ثابت")
    setting.clock.now = WRITTEN_AT + INTERNAL_COMMENT_CHANGE_WINDOW + timedelta(seconds=1)

    with pytest.raises(InternalCommentChangeWindowClosed) as raised:
        _change(setting, change, comment.internal_comment_id, setting.author_id)

    assert raised.value.details["window_minutes"] == "15"
    assert setting.posting.list_internal_comments(setting.complaint_id) == [comment]
    assert len(setting.events) == 1


@pytest.mark.parametrize("change", ["revise", "delete"])
def test_another_staff_member_cannot_change_the_comment(setting, change) -> None:
    comment = setting.posting.post_internal_comment(setting.complaint_id, setting.author_id, "لي")

    with pytest.raises(InternalCommentChangeNotAllowed):
        _change(setting, change, comment.internal_comment_id, uuid4())

    assert setting.posting.list_internal_comments(setting.complaint_id) == [comment]


@pytest.mark.parametrize("change", ["revise", "delete"])
def test_a_comment_of_another_complaint_is_not_found(setting, change) -> None:
    comment = setting.posting.post_internal_comment(uuid4(), setting.author_id, "شكوى أخرى")

    with pytest.raises(InternalCommentNotFound):
        _change(setting, change, comment.internal_comment_id, setting.author_id)


def _change(setting, change, internal_comment_id, account_id) -> None:
    if change == "revise":
        setting.posting.revise_internal_comment(setting.complaint_id, internal_comment_id, account_id, "تغيير")
    else:
        setting.posting.delete_internal_comment(setting.complaint_id, internal_comment_id, account_id)

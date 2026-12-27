"""Small in-memory readers for use-case tests: account display names and AI analysis settings.

Sprint 3 (complaint submission): the account display names only. The AI analysis settings return with the automatic
analysis (Sprint 4).
"""

from collections.abc import Iterable
from uuid import UUID


class InMemoryAccountDisplayNameReader:
    def __init__(self, display_names: dict[UUID, str] | None = None) -> None:
        self.display_names = display_names or {}
        self.read_count = 0

    def display_names_of(self, user_account_ids: Iterable[UUID]) -> dict[UUID, str]:
        self.read_count += 1
        return {account_id: self.display_names[account_id] for account_id in user_account_ids if account_id in self.display_names}

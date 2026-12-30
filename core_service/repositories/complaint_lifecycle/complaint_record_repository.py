"""`SqlAlchemyComplaintRecordRepository`: implements the interfaces in `complaint_record_repository_protocols.py`."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_listing_criteria import (
    COMPLAINT_LISTING_PAGE_SIZE,
    ComplaintListingCriteria,
    ComplaintListingOrder,
    ComplaintListingPage,
)
from core_service.complaint_lifecycle.complaint_reference_number import format_reference_number
from core_service.complaint_lifecycle.complaint_summary import (
    ComplaintDueDateFacts,
    ComplaintExtractedDetail,
    ComplaintSummary,
    ComplaintVisibilityFacts,
    NewComplaint,
    PossibleDuplicateOf,
)
from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow


class SqlAlchemyComplaintRecordRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def _locked_column_value(self, column, complaint_id: UUID):
        value = self._session.execute(
            select(column).where(ComplaintRow.complaint_id == complaint_id).with_for_update()
        ).scalar_one_or_none()
        if value is None:
            raise ComplaintNotFound(complaint_id)
        return value

    def _update_columns(self, complaint_id: UUID, **values: object) -> None:
        self._session.execute(update(ComplaintRow).where(ComplaintRow.complaint_id == complaint_id).values(**values))

    def allocate_reference_number(self) -> str:
        return format_reference_number(
            self._session.execute(text("SELECT nextval('complaint_reference_number_sequence')")).scalar_one()
        )

    def add_new_complaint(self, new_complaint: NewComplaint) -> None:
        self._session.add(
            ComplaintRow(
                complaint_id=new_complaint.complaint_id,
                reference_number=new_complaint.reference_number,
                customer_account_id=new_complaint.customer_account_id,
                complaint_title=new_complaint.complaint_title,
                complaint_description=new_complaint.complaint_description,
                complaint_type_id=new_complaint.complaint_type_id,
                status=ComplaintStatus.NEW,
                department_routing_state=DepartmentRoutingState.AWAITING_ANALYSIS,
                priority_assignment_state=PriorityAssignmentState.AWAITING_ANALYSIS,
            )
        )
        self._session.flush()

    def lock_priority_assignment_state(self, complaint_id: UUID) -> PriorityAssignmentState:
        return self._locked_column_value(ComplaintRow.priority_assignment_state, complaint_id)

    def assign_priority_level(
        self,
        complaint_id: UUID,
        priority_level_id: UUID,
        priority_assignment_state: PriorityAssignmentState,
    ) -> None:
        self._update_columns(
            complaint_id, priority_level_id=priority_level_id, priority_assignment_state=priority_assignment_state
        )

    def lock_department_routing_state(self, complaint_id: UUID) -> DepartmentRoutingState:
        return self._locked_column_value(ComplaintRow.department_routing_state, complaint_id)

    def route_to_department(
        self, complaint_id: UUID, department_id: UUID | None, department_routing_state: DepartmentRoutingState
    ) -> None:
        self._update_columns(
            complaint_id, department_id=department_id, department_routing_state=department_routing_state
        )

    def lock_current_status(self, complaint_id: UUID) -> ComplaintStatus:
        return self._locked_column_value(ComplaintRow.status, complaint_id)

    def set_current_status(self, complaint_id: UUID, new_status: ComplaintStatus) -> None:
        self._update_columns(complaint_id, status=new_status)

    def record_resolution_summary(self, complaint_id: UUID, resolution_summary: str) -> None:
        self._update_columns(complaint_id, resolution_summary=resolution_summary)

    def assign_employee(self, complaint_id: UUID, employee_account_id: UUID) -> None:
        self._locked_column_value(ComplaintRow.complaint_id, complaint_id)  # ComplaintNotFound when missing
        self._update_columns(complaint_id, assigned_employee_account_id=employee_account_id)

    def unassign_employee(self, complaint_id: UUID) -> None:
        self._update_columns(complaint_id, assigned_employee_account_id=None)

    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        return self._session.scalar(
            select(func.count()).select_from(ComplaintRow).where(
                ComplaintRow.assigned_employee_account_id == employee_account_id,
                ComplaintRow.status != ComplaintStatus.CLOSED,
            )
        )

    def find_complaint_visibility_facts(self, complaint_id: UUID) -> ComplaintVisibilityFacts | None:
        row = self._session.execute(
            select(ComplaintRow.customer_account_id, ComplaintRow.assigned_employee_account_id).where(
                ComplaintRow.complaint_id == complaint_id
            )
        ).first()
        return (
            ComplaintVisibilityFacts(complaint_id, row.customer_account_id, row.assigned_employee_account_id)
            if row
            else None
        )

    def list_complaint_summaries(self, visibility_scope, criteria: ComplaintListingCriteria) -> ComplaintListingPage:
        """`visibility_scope` is a `ComplaintVisibilityScope`; its rule is translated here into SQL, field by field.

        The count and the page come from the same conditions. Sprint 4: the criteria give the order and the page only;
        search and filters narrow the conditions from Sprint 6 (FR-20, FR-21).
        """
        conditions = complaint_visibility_conditions(visibility_scope)
        total_count = self._session.scalar(select(func.count()).select_from(ComplaintRow).where(*conditions))
        page_query = (
            _listing_query(conditions, criteria).offset(criteria.first_row_index).limit(COMPLAINT_LISTING_PAGE_SIZE)
        )
        return ComplaintListingPage(self._summaries_of(self._session.scalars(page_query)), total_count, criteria.page_number)

    def lock_complaint_due_date(self, complaint_id: UUID) -> ComplaintDueDateFacts:
        due_date, set_manually, submitted_at = self._session.execute(
            select(ComplaintRow.due_date, ComplaintRow.due_date_set_manually, ComplaintRow.submitted_at)
            .where(ComplaintRow.complaint_id == complaint_id)
            .with_for_update()
        ).one()
        return ComplaintDueDateFacts(due_date, set_manually, submitted_at)

    def write_complaint_due_date(self, complaint_id: UUID, due_date: date | None, set_manually: bool) -> None:
        self._session.execute(
            update(ComplaintRow)
            .where(ComplaintRow.complaint_id == complaint_id)
            .values(due_date=due_date, due_date_set_manually=set_manually)
        )

    def find_complaint_summary(self, complaint_id: UUID) -> ComplaintSummary | None:
        row = self._session.get(ComplaintRow, complaint_id)
        return self._summaries_of([row])[0] if row is not None else None

    def _summaries_of(self, rows) -> list[ComplaintSummary]:
        """The rows as summaries, with the reference numbers of their possible duplicates read in one query."""
        rows = list(rows)
        original_ids = {row.possible_duplicate_of_complaint_id for row in rows} - {None}
        reference_numbers = {
            original_id: reference_number
            for original_id, reference_number in self._session.execute(
                select(ComplaintRow.complaint_id, ComplaintRow.reference_number).where(ComplaintRow.complaint_id.in_(original_ids))
            )
        } if original_ids else {}
        return [_summary_from_row(row, reference_numbers) for row in rows]

    def record_extracted_complaint_details(self, complaint_id: UUID, details: tuple[ComplaintExtractedDetail, ...]) -> None:
        self._update_columns(complaint_id, extracted_complaint_details=[
            {"detail_kind": detail.detail_kind, "detail_text": detail.detail_text} for detail in details
        ])

    def list_complaint_ids_awaiting_analysis(self, submitted_before: datetime) -> list[UUID]:
        return list(
            self._session.scalars(
                select(ComplaintRow.complaint_id)
                .where(
                    ComplaintRow.priority_assignment_state == PriorityAssignmentState.AWAITING_ANALYSIS,
                    ComplaintRow.submitted_at < submitted_before,
                )
                .order_by(ComplaintRow.submitted_at)
            )
        )


def _summary_from_row(row: ComplaintRow, reference_numbers: dict[UUID, str]) -> ComplaintSummary:
    original_id = row.possible_duplicate_of_complaint_id
    return ComplaintSummary(
        complaint_id=row.complaint_id,
        reference_number=row.reference_number,
        customer_account_id=row.customer_account_id,
        complaint_title=row.complaint_title,
        complaint_description=row.complaint_description,
        status=row.status,
        department_routing_state=row.department_routing_state,
        department_id=row.department_id,
        priority_assignment_state=row.priority_assignment_state,
        priority_level_id=row.priority_level_id,
        resolution_summary=row.resolution_summary,
        submitted_at=row.submitted_at,
        assigned_employee_account_id=row.assigned_employee_account_id,
        due_date=row.due_date,
        extracted_complaint_details=None if row.extracted_complaint_details is None else tuple(
            ComplaintExtractedDetail(item["detail_kind"], item["detail_text"]) for item in row.extracted_complaint_details
        ),
        possible_duplicate_of=(
            PossibleDuplicateOf(original_id, reference_numbers[original_id]) if original_id in reference_numbers else None
        ),
        complaint_type_id=row.complaint_type_id,
    )


def _listing_query(conditions: list, criteria: ComplaintListingCriteria):
    newest_first = criteria.order is ComplaintListingOrder.NEWEST_FIRST
    return select(ComplaintRow).where(*conditions).order_by(
        ComplaintRow.submitted_at.desc() if newest_first else ComplaintRow.submitted_at.asc(),
        ComplaintRow.reference_number.desc() if newest_first else ComplaintRow.reference_number.asc(),
    )


def complaint_visibility_conditions(visibility_scope) -> list:
    """The SQL form of a `ComplaintVisibilityScope`; also used by the similar-complaints search (FR-35)."""
    conditions = []
    if visibility_scope.customer_account_id is not None:
        conditions.append(ComplaintRow.customer_account_id == visibility_scope.customer_account_id)
    if visibility_scope.assigned_employee_account_id is not None:
        conditions.append(ComplaintRow.assigned_employee_account_id == visibility_scope.assigned_employee_account_id)
    return conditions

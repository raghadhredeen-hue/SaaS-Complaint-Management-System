"""The fixed type of an account inside a tenant. It decides the frontend area."""

from enum import StrEnum


class AccountType(StrEnum):
    TENANT_ADMIN = "tenant_admin"
    TENANT_EMPLOYEE = "tenant_employee"
    CUSTOMER = "customer"

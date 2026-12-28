"""The classification threshold (FR-36) is the tenant admin's setting, and only theirs."""

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.tenant_setup.ai_analysis_settings_editing import AiAnalysisSettingsEditor
from core_service.tenant_setup.tenant_setup_dependencies import (
    get_ai_analysis_settings_editor,
    get_ai_analysis_settings_reader,
)
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAiAnalysisSettingsRepository


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def client(authenticated) -> TestClient:
    repository = InMemoryAiAnalysisSettingsRepository()
    return TestClient(http_test_application(authenticated, {
        get_ai_analysis_settings_reader: lambda: repository,
        get_ai_analysis_settings_editor: lambda: AiAnalysisSettingsEditor(repository),
    }))


def test_the_tenant_admin_reads_and_changes_the_threshold(client) -> None:
    assert client.get("/api/v1/ai-analysis-settings").json() == {"classification_confidence_threshold": 0.6}

    response = client.put("/api/v1/ai-analysis-settings", json={"classification_confidence_threshold": 0.75})

    assert response.status_code == 200
    assert client.get("/api/v1/ai-analysis-settings").json() == {"classification_confidence_threshold": 0.75}


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_else_reads_or_changes_it(client, authenticated, account_type) -> None:
    authenticated.account = account_with(account_type)

    assert client.get("/api/v1/ai-analysis-settings").status_code == 403
    assert client.put("/api/v1/ai-analysis-settings", json={"classification_confidence_threshold": 0.1}).status_code == 403


@pytest.mark.parametrize("threshold", [-0.1, 1.5, 0.123])
def test_the_threshold_is_between_0_and_1_with_two_decimals(client, threshold) -> None:
    assert client.put("/api/v1/ai-analysis-settings", json={"classification_confidence_threshold": threshold}).status_code == 422

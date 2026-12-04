from datetime import timedelta

import pytest
from django.utils import timezone

from users.models import EmailVerification
from users.tests.conftest import CODE
from users.views import CODE_TIME, MAX_ATTEMPTS, RESEND_COOLDOWN

pytestmark = pytest.mark.django_db

VERIFY_URL = "/auth/verify-email/"
RESEND_URL = "/auth/resend-code/"


def test_not_active_user_can_verify(api_client, pending_user, verification):
    response = api_client.post(
        VERIFY_URL, {"email": pending_user.email, "code": CODE}, format="json"
    )
    assert response.status_code == 200
    pending_user.refresh_from_db()
    assert pending_user.is_active
    assert not EmailVerification.objects.filter(user=pending_user).exists()


def test_active_user_cannot_verify(
    api_client,
    user,
):
    response = api_client.post(
        VERIFY_URL, {"email": user.email, "code": CODE}, format="json"
    )
    assert response.status_code == 400


def test_verify_insensitive_email_case(api_client, pending_user, verification):
    response = api_client.post(
        VERIFY_URL, {"email": pending_user.email.upper(), "code": CODE}, format="json"
    )
    assert response.status_code == 200


def test_verify_code_with_spaces(api_client, pending_user, verification):
    response = api_client.post(
        VERIFY_URL,
        {"email": pending_user.email, "code": f"    {CODE}  "},
        format="json",
    )
    assert response.status_code == 200


def test_cannot_verify_wrong_code(api_client, pending_user, verification):
    response = api_client.post(
        VERIFY_URL, {"email": pending_user.email, "code": "111111"}, format="json"
    )
    assert response.status_code == 400
    pending_user.refresh_from_db()
    verification.refresh_from_db()
    assert not pending_user.is_active
    assert verification.attempts == 1


def test_cannot_verify_expired_code(api_client, pending_user, verification):
    verification.sent_at = timezone.now() - CODE_TIME - timedelta(seconds=1)
    verification.save()
    response = api_client.post(
        VERIFY_URL, {"email": pending_user.email, "code": CODE}, format="json"
    )
    assert response.status_code == 400
    pending_user.refresh_from_db()
    assert not pending_user.is_active


def test_cannot_verify_after_max_attempts(api_client, pending_user, verification):
    verification.attempts = MAX_ATTEMPTS
    verification.save()
    response = api_client.post(
        VERIFY_URL, {"email": pending_user.email, "code": CODE}, format="json"
    )
    assert response.status_code == 400
    pending_user.refresh_from_db()
    assert not pending_user.is_active


def test_cannot_verify_unknown_email(api_client, pending_user, verification):
    response = api_client.post(
        VERIFY_URL, {"email": "unknown@gmail.com", "code": CODE}, format="json"
    )
    assert response.status_code == 400


def test_cannot_resend_before_cooldown(
    api_client, pending_user, verification, mock_send_code
):
    response = api_client.post(RESEND_URL, {"email": pending_user.email}, format="json")
    assert response.status_code == 429
    assert mock_send_code == []


def test_can_resend_after_cooldown(
    api_client, pending_user, verification, mock_send_code
):
    verification.sent_at = timezone.now() - RESEND_COOLDOWN - timedelta(seconds=1)
    verification.save()
    response = api_client.post(RESEND_URL, {"email": pending_user.email}, format="json")
    assert response.status_code == 200
    assert mock_send_code == [pending_user]


def test_active_user_cannot_resend(api_client, user, mock_send_code):
    response = api_client.post(RESEND_URL, {"email": user.email}, format="json")
    assert response.status_code == 200
    assert mock_send_code == []

from datetime import timedelta

import pytest
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

pytestmark = pytest.mark.django_db

LOG_IN_URL = "/auth/login/"
REFRESH_URL = "/auth/login/refresh/"
PROTECTED_URL = "/auth/users/me/"


def test_successful_login(api_client, user):
    response = api_client.post(
        LOG_IN_URL, {"username": user.username, "password": "bAC78bge"}, format="json"
    )
    assert response.status_code == 200
    assert "access" in response.data and "refresh" in response.data


@pytest.mark.parametrize(
    "username, password",
    [
        ("user", "wrong-password"),
        ("wrong_username", "bAC78bge"),
    ],
)
def test_cannot_login_with_wrong_password_or_username(
    api_client, user, username, password
):
    response = api_client.post(
        LOG_IN_URL, {"username": username, "password": password}, format="json"
    )
    assert response.status_code == 401
    assert "access" not in response.data and "refresh" not in response.data


def test_inactive_cannot_login(api_client, pending_user):
    response = api_client.post(
        LOG_IN_URL,
        {"username": pending_user.username, "password": "bAC78bge"},
        format="json",
    )
    assert response.status_code == 401
    assert "access" not in response.data and "refresh" not in response.data


def test_can_access_with_valid_token(api_client, user):
    token = AccessToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token)}")
    response = api_client.get(PROTECTED_URL, {}, format="json")
    assert response.status_code == 200


def test_cannot_access_without_token(api_client, user):
    response = api_client.get(PROTECTED_URL, {}, format="json")
    assert response.status_code == 401


def test_cannot_access_with_expired_token(api_client, user):
    token = AccessToken.for_user(user)
    token.set_exp(lifetime=-timedelta(seconds=1))
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token)}")
    response = api_client.get(PROTECTED_URL, {}, format="json")
    assert response.status_code == 401


def test_refresh_gets_access(api_client, user):
    refresh = RefreshToken.for_user(user)
    response = api_client.post(REFRESH_URL, {"refresh": str(refresh)}, format="json")
    assert response.status_code == 200
    assert "access" in response.data


def test_invalid_refresh_cannot_get_access(api_client, user):
    response = api_client.post(
        REFRESH_URL, {"refresh": "invalid_refresh"}, format="json"
    )
    assert response.status_code == 401

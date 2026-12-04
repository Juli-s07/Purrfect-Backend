import pytest

from core.models import Breeder, BreederApplication

pytestmark = pytest.mark.django_db

APPLY_URL = "/api/breeder-applications/"

ACTIONS = {
    "approve": lambda application: (
        f"/api/breeder-applications/{application.id}/approve/"
    ),
    "reject": lambda application: f"/api/breeder-applications/{application.id}/reject/",
}


def act(client, action, app):
    return client.post(ACTIONS[action](app), format="json")


def test_anonymous_cannot_send_application(api, application_payload):
    response = api.post(APPLY_URL, application_payload, format="json")
    assert response.status_code == 401
    assert not BreederApplication.objects.count() == 1


def test_user_can_apply_without_pending(user_client, user, application_payload):
    response = user_client.post(APPLY_URL, application_payload, format="json")
    assert response.status_code == 201
    application = BreederApplication.objects.get(user=user)
    assert application.status == BreederApplication.Status.PENDING


def test_user_cannot_apply_with_pending(
    user_client, user, application_payload, application
):
    response = user_client.post(APPLY_URL, application_payload, format="json")
    assert response.status_code == 409
    assert BreederApplication.objects.filter(user=user).count() == 1


def test_user_can_apply_after_rejection(
    user_client, user, application_payload, make_application
):
    make_application(user, status=BreederApplication.Status.REJECTED)
    response = user_client.post(APPLY_URL, application_payload, format="json")
    assert response.status_code == 201
    assert BreederApplication.objects.filter(user=user).count() == 2


def test_breeder_cannot_apply(breeder_client, application_payload):
    response = breeder_client.post(APPLY_URL, application_payload, format="json")
    assert response.status_code == 409


@pytest.mark.parametrize(
    "action, expected_code, expected_status",
    [
        ("approve", 201, BreederApplication.Status.APPROVED),
        ("reject", 204, BreederApplication.Status.REJECTED),
    ],
)
def test_admin_reviews_application(
    admin_client, admin, application, action, expected_code, expected_status
):
    assert act(admin_client, action, application).status_code == expected_code
    application.refresh_from_db()
    assert application.status == expected_status
    assert application.reviewed_by == admin
    assert application.reviewed_at is not None


@pytest.mark.parametrize("action", ["approve", "reject"])
@pytest.mark.parametrize(
    "client_name, expected",
    [
        ("api", 401),
        ("user_client", 403),
        ("breeder_client", 403),
    ],
)
def test_non_admin_cannot_review(
    request, action, client_name, expected, user, application
):
    client = request.getfixturevalue(client_name)
    assert act(client, action, application).status_code == expected
    application.refresh_from_db()
    assert application.status == BreederApplication.Status.PENDING
    assert not Breeder.objects.filter(user=user).exists()


@pytest.mark.parametrize("first", ["approve", "reject"])
@pytest.mark.parametrize("second", ["approve", "reject"])
def test_cannot_review_twice(admin_client, application, first, second):
    act(admin_client, first, application)
    assert act(admin_client, second, application).status_code == 409
    application.refresh_from_db()
    assert application.status == (
        BreederApplication.Status.APPROVED
        if first == "approve"
        else BreederApplication.Status.REJECTED
    )

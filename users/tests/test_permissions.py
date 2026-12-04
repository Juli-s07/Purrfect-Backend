import pytest

from core.models import Cat

pytestmark = pytest.mark.django_db

LIST_URL = "/api/cats/"


def detail_url(cat):
    return f"/api/cats/{cat.id}/"


# - - - - - - - - - - GET - - - - - - - - - -


@pytest.mark.parametrize(
    "client_name",
    [
        "api_client",
        "user_client",
        "breeder_client",
        "admin_client",
    ],
)
def test_can_get_cat_list(request, client_name, cat, other_cat):
    client = request.getfixturevalue(client_name)
    response = client.get(LIST_URL)
    assert response.status_code == 200
    assert response.data["total"] == 2


@pytest.mark.parametrize(
    "client_name",
    [
        "api_client",
        "user_client",
        "breeder_client",
        "admin_client",
    ],
)
def test_can_get_cat_detail(request, client_name, cat):
    client = request.getfixturevalue(client_name)
    response = client.get(detail_url(cat))
    assert response.status_code == 200
    assert response.data["id"] == cat.id


# - - - - - - - - - - POST - - - - - - - - -


@pytest.mark.parametrize(
    "client_name, expected",
    [
        ("api_client", 401),
        ("user_client", 403),
        ("breeder_client", 201),
    ],
)
def test_can_create_cat(request, client_name, expected, cat_payload):
    client = request.getfixturevalue(client_name)
    response = client.post(LIST_URL, cat_payload, format="json")
    assert response.status_code == expected


def test_admin_can_create_cat(admin_client, breeder, cat_payload):
    cat_payload["breeder_id"] = breeder.id
    response = admin_client.post(LIST_URL, cat_payload, format="json")
    assert response.status_code == 201
    assert Cat.objects.get(id=response.data["id"]).breeder == breeder


def test_breeder_cannot_create_cat_for_other_breeder(
    breeder_client, breeder, other_breeder, cat_payload
):
    cat_payload["breeder_id"] = other_breeder.id
    response = breeder_client.post(LIST_URL, cat_payload, format="json")
    assert response.status_code == 201
    assert Cat.objects.get(id=response.data["id"]).breeder == breeder


# - - - - - - - - - - PATCH - - - - - - - - -


@pytest.mark.parametrize(
    "client_name, expected",
    [
        ("api_client", 401),
        ("user_client", 403),
        ("breeder_client", 403),
    ],
)
def test_cannot_change_other_cat(request, client_name, expected, other_cat):
    client = request.getfixturevalue(client_name)
    response = client.patch(detail_url(other_cat), {"name": "New name"}, format="json")
    assert response.status_code == expected
    other_cat.refresh_from_db()
    assert other_cat.name == "Jasmin"


def test_admin_can_change_other_cat(admin_client, other_cat):
    response = admin_client.patch(
        detail_url(other_cat), {"name": "New name"}, format="json"
    )
    assert response.status_code == 200
    other_cat.refresh_from_db()
    assert other_cat.name == "New name"


def test_breeder_can_change_own_cat(request, breeder_client, cat):
    response = breeder_client.patch(
        detail_url(cat), {"name": "New name"}, format="json"
    )
    assert response.status_code == 200
    cat.refresh_from_db()
    assert cat.name == "New name"


def test_breeder_cannot_reassign_cat_for_other_breeder(
    breeder_client, breeder, other_breeder, cat
):
    response = breeder_client.patch(
        detail_url(cat), {"breeder_id": other_breeder.id}, format="json"
    )
    assert response.status_code == 200
    cat.refresh_from_db()
    assert cat.breeder_id == breeder.id
    assert cat.breeder == breeder


# - - - - - - - - - DELETE - - - - - - - - -


@pytest.mark.parametrize(
    "client_name, expected",
    [
        ("api_client", 401),
        ("user_client", 403),
        ("breeder_client", 403),
    ],
)
def test_cannot_delete_other_cat(request, client_name, expected, other_cat):
    client = request.getfixturevalue(client_name)
    response = client.delete(detail_url(other_cat))
    assert response.status_code == expected
    assert Cat.objects.filter(id=other_cat.id).exists()


def test_admin_can_delete_other_cat(request, admin_client, other_cat):
    response = admin_client.delete(detail_url(other_cat))
    assert response.status_code == 204
    assert Cat.objects.filter(id=other_cat.id).exists() is False


def test_breeder_can_delete_own_cat(request, breeder_client, cat):
    response = breeder_client.delete(detail_url(cat))
    assert response.status_code == 204
    assert Cat.objects.filter(id=cat.id).exists() is False

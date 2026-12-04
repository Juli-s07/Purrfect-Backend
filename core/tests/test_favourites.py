import pytest

from core.models import Favourite

pytestmark = pytest.mark.django_db

FAVOURITES_URL = "/api/favorites/"
CATS_URL = "/api/cats/"


def favourite_url(cat_id):
    return f"/api/cats/{cat_id}/favorite/"


def cat_url(cat_id):
    return f"/api/cats/{cat_id}/"


def test_anonymous_cannot_add_favourite(api, cat):
    response = api.put(favourite_url(cat.id))

    assert response.status_code == 401
    assert Favourite.objects.count() == 0


def test_anonymous_cannot_remove_favourite(api, cat, like):
    like(cat)
    response = api.delete(favourite_url(cat.id))

    assert response.status_code == 401
    assert Favourite.objects.count() == 1


def test_anonymous_cannot_get_list_favourites(api):
    response = api.get(FAVOURITES_URL)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "account_name, client_name",
    [
        ("user", "user_client"),
        ("breeder_user", "breeder_client"),
        ("admin", "admin_client"),
    ],
)
def test_not_anonymous_can_add_favourite(request, cat, account_name, client_name):
    account = request.getfixturevalue(account_name)
    client = request.getfixturevalue(client_name)
    response = client.put(favourite_url(cat.id))

    assert response.status_code == 201
    assert Favourite.objects.filter(user=account, cat=cat).count() == 1


@pytest.mark.parametrize(
    "account_name, client_name",
    [
        ("user", "user_client"),
        ("breeder_user", "breeder_client"),
        ("admin", "admin_client"),
    ],
)
def test_not_anonymous_can_remove_favourite(
    request, cat, account_name, client_name, like
):
    account = request.getfixturevalue(account_name)
    client = request.getfixturevalue(client_name)
    like(cat, account)
    response = client.delete(favourite_url(cat.id))

    assert response.status_code == 204
    assert not Favourite.objects.filter(user=account, cat=cat).exists()


@pytest.mark.parametrize(
    "account_name, client_name",
    [
        ("user", "user_client"),
        ("breeder_user", "breeder_client"),
        ("admin", "admin_client"),
    ],
)
def test_not_anonymous_can_get_only_own_favourites(
    request, cats, account_name, client_name, like, other_user
):
    account = request.getfixturevalue(account_name)
    client = request.getfixturevalue(client_name)
    like(cats[0], account)
    like(cats[1], account)
    like(cats[2], other_user)
    response = client.get(FAVOURITES_URL)

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.data}
    own_ids = set(
        Favourite.objects.filter(user=account).values_list("cat_id", flat=True)
    )
    assert returned_ids == own_ids == {cats[0].pk, cats[1].pk}


def test_adding_favourite_twice_does_not_duplicate(user_client, user, cat):
    user_client.put(favourite_url(cat.pk))
    response = user_client.put(favourite_url(cat.pk))
    assert response.status_code == 200
    assert Favourite.objects.filter(user=user, cat=cat).count() == 1


def test_removing_not_favourite_cat_is_ok(user_client, cat):
    response = user_client.delete(favourite_url(cat.pk))
    assert response.status_code == 204


def test_favourites_list_is_empty_by_default(user_client):
    response = user_client.get(FAVOURITES_URL)
    assert response.status_code == 200
    assert response.data == []


def test_deleting_cat_removes_favourites(cat, like):
    like(cat)
    cat.delete()
    assert Favourite.objects.count() == 0


def test_cannot_remove_unknown_cat(user_client):
    response = user_client.delete(favourite_url(999999))
    assert response.status_code == 404


def test_cannot_add_unknown_cat(user_client):
    response = user_client.put(favourite_url(999999))
    assert response.status_code == 404


def test_remove_does_not_touch_other_users_favourite(
    user_client, other_user, cat, like
):
    like(cat, other_user)
    user_client.delete(favourite_url(cat.id))
    assert Favourite.objects.filter(user=other_user, cat=cat).exists()

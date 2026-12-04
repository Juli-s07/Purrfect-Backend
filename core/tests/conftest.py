import json
from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from core.models import Breed, Breeder, BreederApplication, Cat, Favourite

User = get_user_model()


@pytest.fixture
def breeder(db):
    user = get_user_model().objects.create_user(
        username="testbreeder",
        email="breeder@example.com",
        password="pass12345",
        role=User.Role.BREEDER,
    )
    return Breeder.objects.create(
        user=user,
        name="Test cattery",
        country_code="UA",
        city="Kyiv",
        phone="000",
    )


@pytest.fixture
def other_breeder(db):
    user = get_user_model().objects.create_user(
        username="otherbreeder",
        email="other@example.com",
        password="pass12345",
    )
    return Breeder.objects.create(
        user=user,
        name="Other cattery",
        country_code="PL",
        city="Warsaw",
        phone="111",
    )


@pytest.fixture
def breed(db):
    return Breed.objects.create(name="Test breed")


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def make_cat(db):
    def _make_cat(
        breed,
        breeder,
        name,
        sex,
        birth_date,
        mother=None,
        father=None,
        status=Cat.Status.AVAILABLE,
    ):
        return Cat.objects.create(
            name=name,
            sex=sex,
            breed=breed,
            breeder=breeder,
            birth_date=birth_date,
            price=100,
            photo_url="https://example.com/cat.jpg",
            mother=mother,
            father=father,
            status=status,
        )

    return _make_cat


@pytest.fixture
def cat_payload():
    def _cat_payload(breed, breeder, **extra):
        payload = {
            "name": "Kitten",
            "sex": Cat.Sex.FEMALE,
            "breed_id": breed.pk,
            "breeder_id": breeder.pk,
            "birth_date": date(2024, 1, 1),
            "price": 100,
            "photo_url": "https://example.com/cat.jpg",
        }
        payload.update(extra)
        return payload

    return _cat_payload


@pytest.fixture
def user(db) -> User:
    return User.objects.create_user(
        username="user",
        password="bAC78bge",
        email="user@gmail.com",
        role=User.Role.USER,
    )


@pytest.fixture
def user_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def other_user(db) -> User:
    return User.objects.create_user(
        username="other",
        password="bAC78bge",
        email="other@gmail.com",
        role=User.Role.USER,
    )


@pytest.fixture
def other_user_client(other_user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


@pytest.fixture
def breeder_client(breeder) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=breeder.user)
    return client


@pytest.fixture
def breeder_user(breeder) -> User:
    return breeder.user


@pytest.fixture
def admin(db) -> User:
    return User.objects.create_user(
        username="admin",
        password="1234",
        email="admin@gmail.com",
        is_staff=True,
    )


@pytest.fixture
def admin_client(admin) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=admin)
    return client


@pytest.fixture
def application_payload():
    return {
        "name": "Cattery",
        "country_code": "UA",
        "city": "Kyiv",
        "phone": "+380991112233",
    }


@pytest.fixture
def make_application():
    def _make(user, status=BreederApplication.Status.PENDING, **extra):
        data = {
            "user": user,
            "name": "My Cattery",
            "country_code": "UA",
            "city": "Kyiv",
            "phone": "+380501234567",
            "status": status,
        }
        data.update(extra)
        return BreederApplication.objects.create(**data)

    return _make


@pytest.fixture
def application(user, make_application):
    return make_application(user)


@pytest.fixture
def clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def gemini_settings(settings):
    settings.GEMINI_API_KEY = "test-key"
    settings.GEMINI_MODEL = "gemini-3.5-flash-lite"
    settings.GEMINI_TIMEOUT = 10


@pytest.fixture
def available_cat(breed, breeder, make_cat):
    return make_cat(breed, breeder, "Murka", Cat.Sex.FEMALE, date(2024, 1, 1))


@pytest.fixture
def fake_gemini_response():
    def _fake(mock_genai, matches):
        mock_genai.Client.return_value.interactions.create.return_value.output_text = (
            json.dumps({"matches": matches})
        )

    return _fake


@pytest.fixture
def cat(breed, breeder) -> Cat:
    return Cat.objects.create(
        name="Murka",
        sex=Cat.Sex.FEMALE,
        breed=breed,
        breeder=breeder,
        birth_date=date(2023, 1, 1),
        price=300,
        photo_url="https://example.com/murka.jpg",
    )


@pytest.fixture
def sold_cat(breed, breeder) -> Cat:
    return Cat.objects.create(
        name="Sold",
        sex=Cat.Sex.MALE,
        breed=breed,
        breeder=breeder,
        birth_date=date(2023, 1, 1),
        price=300,
        photo_url="https://example.com/sold.jpg",
        status=Cat.Status.SOLD,
    )


@pytest.fixture
def cats(breed, breeder) -> list[Cat]:
    """[0] Murka (female), [1] Barsik (male), [2] Kex (male)."""
    return [
        Cat.objects.create(
            name="Murka",
            sex=Cat.Sex.FEMALE,
            breed=breed,
            breeder=breeder,
            birth_date=date(2023, 1, 1),
            price=300,
            photo_url="https://example.com/1.jpg",
        ),
        Cat.objects.create(
            name="Barsik",
            sex=Cat.Sex.MALE,
            breed=breed,
            breeder=breeder,
            birth_date=date(2023, 1, 1),
            price=300,
            photo_url="https://example.com/2.jpg",
        ),
        Cat.objects.create(
            name="Kex",
            sex=Cat.Sex.MALE,
            breed=breed,
            breeder=breeder,
            birth_date=date(2023, 1, 1),
            price=300,
            photo_url="https://example.com/3.jpg",
        ),
    ]


@pytest.fixture
def like(user):
    def _like(cat, by=None):
        return Favourite.objects.create(user=by or user, cat=cat)

    return _like

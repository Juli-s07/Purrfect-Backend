from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from rest_framework.test import APIClient

from core.models import Breed, Breeder, Cat
from users.models import EmailVerification

User = get_user_model()

# - - - - - - - - - - - - - АНОНІМ - - - - - - - - - - - -


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


#  - - - - - - - - - - - КОРИСТУВАЧ - - - - - - - - - - -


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


#  - - - - - - - - - - - ЗАВОДЧИК - - - - - - - - - - - -


@pytest.fixture
def breeder_user(db) -> User:
    return User.objects.create_user(
        username="breeder",
        password="bAC78bge",
        email="breeder@gmail.com",
        role=User.Role.BREEDER,
    )


@pytest.fixture
def breeder(breeder_user) -> Breeder:
    return Breeder.objects.create(
        user=breeder_user,
        name="Cattery",
        country_code="UA",
        city="Kyiv",
        phone="+380501234567",
    )


@pytest.fixture
def breeder_client(breeder) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=breeder.user)
    return client


@pytest.fixture
def other_breeder_user(db) -> User:
    return User.objects.create_user(
        username="other_breeder",
        password="bAC78bge",
        email="other_breeder@gmail.com",
        role=User.Role.BREEDER,
    )


@pytest.fixture
def other_breeder(other_breeder_user) -> Breeder:
    return Breeder.objects.create(
        user=other_breeder_user,
        name="Other Cattery",
        country_code="PL",
        city="Warsaw",
        phone="+48123456789",
    )


#  - - - - - - - - - - - - АДМІН - - - - - - - - - - - -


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


#  - - - - - - - - - - - - ПОРОДА - - - - - - - - - - - -


@pytest.fixture
def breed(db) -> Breed:
    return Breed.objects.create(name="Scottish straight")


#  - - - - - - - - - - - - КОТИ - - - - - - - - - - - -


@pytest.fixture
def cat(db, breed, breeder) -> Cat:
    return Cat.objects.create(
        name="Murka",
        sex=Cat.Sex.FEMALE,
        breed=breed,
        breeder=breeder,
        birth_date=date(2023, 1, 1),
        price=10000,
        photo_url="https://example.com/murka.jpg",
    )


@pytest.fixture
def other_cat(db, breed, other_breeder) -> Cat:
    return Cat.objects.create(
        name="Jasmin",
        sex=Cat.Sex.FEMALE,
        breed=breed,
        breeder=other_breeder,
        birth_date=date(2024, 1, 1),
        price=15000,
        photo_url="https://example.com/jasmin.jpg",
    )


@pytest.fixture
def cat_payload(breed) -> dict:  # заповнений словник для POST
    return {
        "name": "Barsik",
        "sex": "male",
        "breed_id": breed.id,
        "birth_date": "2024-03-10",
        "price": 200,
        "photo_url": "https://example.com/barsik.jpg",
    }


#  - - - - - - - - - - - ВЕРИФІКАЦІЯ - - - - - - - - - - -


@pytest.fixture
def pending_user(db) -> User:
    return User.objects.create_user(
        username="pending_user",
        password="bAC78bge",
        email="pending_user@gmail.com",
        role=User.Role.USER,
        is_active=False,
    )


CODE = "123456"


@pytest.fixture
def verification(pending_user) -> EmailVerification:
    return EmailVerification.objects.create(
        user=pending_user,
        code_hash=make_password(CODE),
    )


# для заміни реального надсилання листа
@pytest.fixture
def mock_send_code(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "users.views.send_verification_code", lambda user: calls.append(user)
    )
    return calls

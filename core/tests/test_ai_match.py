from datetime import date
from unittest.mock import patch

import pytest

from core.ai_match import MAX_REASONS, REASON_MAX_LEN
from core.models import Cat

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("clear_throttle_cache", "gemini_settings"),
]


def test_guest_can_get_ai_match(api, available_cat, fake_gemini_response):
    with patch("core.ai_match.genai") as mock_genai:
        fake_gemini_response(
            mock_genai, [{"id": available_cat.pk, "reasons": ["calm temperament"]}]
        )

        response = api.post(
            "/api/ai/match/", {"preferences": "a calm cat"}, format="json"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    assert data["matches"][0]["cat"]["id"] == available_cat.pk
    assert data["matches"][0]["cat"]["name"] == "Murka"
    assert data["matches"][0]["reasons"] == ["calm temperament"]


def test_authenticated_user_can_get_ai_match(
    user_client, available_cat, fake_gemini_response
):
    with patch("core.ai_match.genai") as mock_genai:
        fake_gemini_response(
            mock_genai, [{"id": available_cat.pk, "reasons": ["friendly"]}]
        )

        response = user_client.post(
            "/api/ai/match/", {"preferences": "friendly cat"}, format="json"
        )

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_invalid_payload_returns_400(api):
    with patch("core.ai_match.genai") as mock_genai:
        response = api.post("/api/ai/match/", {"preferences": ""}, format="json")

    assert response.status_code == 400
    assert "preferences" in response.json()["errors"]
    mock_genai.Client.assert_not_called()


def test_invalid_breed_returns_400(api):
    with patch("core.ai_match.genai") as mock_genai:
        response = api.post(
            "/api/ai/match/",
            {"preferences": "calm cat", "breed_id": 999999},
            format="json",
        )

    assert response.status_code == 400
    assert "breed_id" in response.json()["errors"]
    mock_genai.Client.assert_not_called()


def test_missing_api_key_returns_503(api, settings):
    settings.GEMINI_API_KEY = ""

    with patch("core.ai_match.genai") as mock_genai:
        response = api.post(
            "/api/ai/match/", {"preferences": "calm cat"}, format="json"
        )

    assert response.status_code == 503
    assert response.json()["message"] == "API key is not configured"
    mock_genai.Client.assert_not_called()


def test_gemini_error_returns_503(api, available_cat):
    with patch("core.ai_match.genai") as mock_genai:
        mock_genai.Client.side_effect = RuntimeError("boom")

        response = api.post(
            "/api/ai/match/", {"preferences": "calm cat"}, format="json"
        )

    assert response.status_code == 503
    assert response.json()["message"] == "AI match service is temporarily unavailable"


def test_only_filtered_available_cats_are_sent_to_gemini(
    api, breed, breeder, other_breeder, make_cat, available_cat, fake_gemini_response
):
    make_cat(
        breed,
        breeder,
        "ReservedCat",
        Cat.Sex.FEMALE,
        date(2024, 1, 1),
        status=Cat.Status.RESERVED,
    )
    make_cat(breed, breeder, "MaleCat", Cat.Sex.MALE, date(2024, 1, 1))
    other_breed = breed.__class__.objects.create(name="Other breed")
    make_cat(other_breed, breeder, "OtherBreedCat", Cat.Sex.FEMALE, date(2024, 1, 1))

    with patch("core.ai_match.genai") as mock_genai:
        fake_gemini_response(mock_genai, [])

        response = api.post(
            "/api/ai/match/",
            {"preferences": "calm cat", "sex": "female", "breed_id": breed.pk},
            format="json",
        )

        prompt = mock_genai.Client.return_value.interactions.create.call_args.kwargs[
            "input"
        ]

    assert response.status_code == 200
    assert "Murka" in prompt
    assert "ReservedCat" not in prompt
    assert "MaleCat" not in prompt
    assert "OtherBreedCat" not in prompt


def test_unknown_duplicate_ids_and_reason_limits_are_handled(
    api, breed, breeder, make_cat, fake_gemini_response
):
    cat1 = make_cat(breed, breeder, "FirstCat", Cat.Sex.FEMALE, date(2024, 1, 1))
    cat2 = make_cat(breed, breeder, "SecondCat", Cat.Sex.FEMALE, date(2024, 1, 1))

    long_reason = "r" * 1000
    with patch("core.ai_match.genai") as mock_genai:
        fake_gemini_response(
            mock_genai,
            [
                {
                    "id": cat1.pk,
                    "name": "HACKED",
                    "reasons": [long_reason] + [f"reason {i}" for i in range(5)],
                },
                {"id": cat1.pk, "reasons": ["duplicate"]},
                {"id": 999999, "reasons": ["unknown"]},
                {"id": cat2.pk, "reasons": ["short"]},
            ],
        )

        response = api.post(
            "/api/ai/match/", {"preferences": "calm cat"}, format="json"
        )

    data = response.json()
    assert response.status_code == 200
    assert [m["cat"]["id"] for m in data["matches"]] == [cat1.pk, cat2.pk]
    assert data["matches"][0]["cat"]["name"] == "FirstCat"  # from DB, not Gemini
    assert len(data["matches"][0]["reasons"]) == MAX_REASONS
    assert len(data["matches"][0]["reasons"][0]) == int(REASON_MAX_LEN * 1.5)

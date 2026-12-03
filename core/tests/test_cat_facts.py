from unittest.mock import patch
from urllib.error import URLError

import pytest

CAT_FACT_URL = "/api/cat-fact/"
UNAVAILABLE_MESSAGE = "Cat facts service is temporarily unavailable"


def test_cat_fact_success(api):
    with patch("core.cat_facts.urlopen") as mock_urlopen:
        mock_urlopen.return_value.__enter__.return_value.read.return_value = (
            b'{"fact": "  Cats purr.  "}'
        )
        response = api.get(CAT_FACT_URL)

    assert response.status_code == 200
    assert response.data == {"fact": "Cats purr."}


def test_cat_fact_sends_user_agent(api):
    with patch("core.cat_facts.urlopen") as mock_urlopen:
        mock_urlopen.return_value.__enter__.return_value.read.return_value = (
            b'{"fact": "Cats purr."}'
        )

        api.get(CAT_FACT_URL)

    request = mock_urlopen.call_args.args[0]
    assert request.get_header("User-agent") == "PurrfectBackend/1.0"


def test_cat_fact_unavailable_when_api_fails(api):
    with patch("core.cat_facts.urlopen", side_effect=URLError("down")):
        response = api.get(CAT_FACT_URL)

    assert response.status_code == 503
    assert response.data["message"] == UNAVAILABLE_MESSAGE


def test_cat_fact_unavailable_on_timeout(api):
    with patch("core.cat_facts.urlopen", side_effect=TimeoutError):
        response = api.get(CAT_FACT_URL)

    assert response.status_code == 503
    assert response.data["message"] == UNAVAILABLE_MESSAGE


@pytest.mark.parametrize("payload", [b"not-json", b'{"fact": ""}', b"{}", b"[]"])
def test_cat_fact_unavailable_on_invalid_payload(api, payload):
    with patch("core.cat_facts.urlopen") as mock_urlopen:
        mock_urlopen.return_value.__enter__.return_value.read.return_value = payload

        response = api.get(CAT_FACT_URL)

    assert response.status_code == 503
    assert response.data["message"] == UNAVAILABLE_MESSAGE

import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from .exceptions import CatFactUnavailable

CAT_FACTS_URL = "https://catfact.ninja/fact"
CAT_FACTS_TIMEOUT = 5
CAT_FACTS_USER_AGENT = "PurrfectBackend/1.0"


def get_random_cat_fact():
    request = Request(
        CAT_FACTS_URL,
        headers={"User-Agent": CAT_FACTS_USER_AGENT},
    )
    try:
        with urlopen(request, timeout=CAT_FACTS_TIMEOUT) as response:
            data = json.load(response)
    except (URLError, TimeoutError, ValueError) as exc:
        raise CatFactUnavailable from exc

    fact = data.get("fact") if isinstance(data, dict) else None
    if not isinstance(fact, str) or not fact.strip():
        raise CatFactUnavailable

    return fact.strip()

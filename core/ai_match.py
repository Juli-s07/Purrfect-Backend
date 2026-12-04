import json
import logging

from django.conf import settings
from django_countries import countries
from google import genai

from .exceptions import GeminiUnavailable
from .models import Cat

logger = logging.getLogger(__name__)

TOP_N = 5
MAX_REASONS = 4
REASON_MAX_LEN = 200

MATCH_SCHEMA = {
    "type": "object",
    "properties": {
        "matches": {
            "type": "array",
            "maxItems": TOP_N,
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "reasons": {
                        "type": "array",
                        "maxItems": MAX_REASONS,
                        "items": {
                            "type": "string",
                            "maxLength": REASON_MAX_LEN,
                        },
                    },
                },
                "required": ["id", "reasons"],
            },
        }
    },
    "required": ["matches"],
}


def build_candidates(sex=None, max_price=None, country_code=None, breed_id=None):
    cats = Cat.objects.filter(status=Cat.Status.AVAILABLE)

    if sex:
        cats = cats.filter(sex=sex)
    if max_price is not None:
        cats = cats.filter(price__lte=max_price)
    if country_code:
        cats = cats.filter(breeder__country_code=country_code)
    if breed_id is not None:
        cats = cats.filter(breed_id=breed_id)

    cats = cats.select_related("breed", "breeder").order_by("-created_at")

    country_names = dict(countries)
    return [
        {
            "id": cat.pk,
            "name": cat.name,
            "sex": cat.sex,
            "breed": cat.breed.name,
            "birth_date": cat.birth_date.isoformat(),
            "price": cat.price,
            "country": country_names.get(str(cat.breeder.country_code), ""),
            "city": cat.breeder.city,
            "description": cat.description[:300],
        }
        for cat in cats
    ]


def build_prompt(preferences, candidates):

    return f"""
You are an assistant that helps users find a cat for purchase.
Choose ONLY from the available cats listed below. Do not invent IDs.
Return up to {TOP_N} best matches. For each cat, provide no more than {MAX_REASONS} short reasons,
each up to ~{REASON_MAX_LEN} characters.
Write reasons in English, as short phrases.
If no cat is a good fit, return an empty matches list.

User preferences:
{preferences}

Available cats (JSON):
{json.dumps(candidates, ensure_ascii=False)}
""".strip()


def get_gemini_matches(prompt):
    if not settings.GEMINI_API_KEY:
        logger.error("GEMINI_API_KEY is not configured")
        raise GeminiUnavailable("API key is not configured")
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        interaction = client.interactions.create(
            model=settings.GEMINI_MODEL,
            input=prompt,
            store=False,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": MATCH_SCHEMA,
            },
        )
        return json.loads(interaction.output_text)
    except Exception as exc:
        logger.exception("Gemini AI match request failed")
        raise GeminiUnavailable() from exc


def validate_matches(raw_matches, candidate_ids):
    if not isinstance(raw_matches, dict):
        raise GeminiUnavailable("Invalid Gemini response")

    items = raw_matches.get("matches")
    if not isinstance(items, list):
        raise GeminiUnavailable("Invalid Gemini response")

    allowed = set(candidate_ids)
    seen = set()
    matches = []

    for item in items:
        if not isinstance(item, dict):
            continue
        cat_id = item.get("id")
        if cat_id not in allowed or cat_id in seen:
            continue

        reasons = item.get("reasons")
        if not isinstance(reasons, list):
            reasons = []
        clean_reasons = []
        for reason in reasons:
            if not isinstance(reason, str):
                continue
            reason = reason.strip()[: int(REASON_MAX_LEN * 1.5)]
            if reason:
                clean_reasons.append(reason)
            if len(clean_reasons) == MAX_REASONS:
                break

        seen.add(cat_id)
        matches.append(
            {
                "id": cat_id,
                "reasons": clean_reasons,
            }
        )

    return matches[:TOP_N]


def find_matches(
    preferences, sex=None, max_price=None, country_code=None, breed_id=None
):
    candidates = build_candidates(sex, max_price, country_code, breed_id)
    candidate_ids = [item["id"] for item in candidates]

    prompt = build_prompt(preferences, candidates)
    raw = get_gemini_matches(prompt)
    validated = validate_matches(raw, candidate_ids)

    # дані кота беремо з БД, а не з відповіді Gemini
    cats_by_id = Cat.objects.in_bulk([item["id"] for item in validated])
    result = []
    for item in validated:
        cat = cats_by_id.get(item["id"])
        if cat is None:
            continue
        result.append(
            {
                "cat": cat,
                "reasons": item["reasons"],
            }
        )
    return result

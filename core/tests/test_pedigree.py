from datetime import date, timedelta

import pytest
from django.utils import timezone

from core.models import Cat
from core.serializers import CatSerializer

pytestmark = pytest.mark.django_db


def test_serializer_rejects_male_mother(breed, breeder, make_cat, cat_payload):
    mother = make_cat(breed, breeder, "Tom", Cat.Sex.MALE, date(2020, 1, 1))
    serializer = CatSerializer(data=cat_payload(breed, breeder, mother_id=mother.pk))

    assert not serializer.is_valid()
    assert "mother" in serializer.errors


def test_serializer_accepts_valid_parents(breed, breeder, make_cat, cat_payload):
    mother = make_cat(breed, breeder, "Mimi", Cat.Sex.FEMALE, date(2020, 1, 1))
    father = make_cat(breed, breeder, "Leo", Cat.Sex.MALE, date(2020, 2, 1))
    serializer = CatSerializer(
        data=cat_payload(breed, breeder, mother_id=mother.pk, father_id=father.pk)
    )

    assert serializer.is_valid(), serializer.errors
    cat = serializer.save()
    assert cat.mother == mother
    assert cat.father == father


def test_serializer_rejects_self_as_parent(breed, breeder, make_cat):
    cat = make_cat(breed, breeder, "Self", Cat.Sex.FEMALE, date(2020, 1, 1))
    serializer = CatSerializer(cat, data={"mother_id": cat.pk}, partial=True)

    assert not serializer.is_valid()
    assert "detail" in serializer.errors


def test_serializer_rejects_future_birth_date(breed, breeder, cat_payload):
    future = timezone.localdate() + timedelta(days=1)
    serializer = CatSerializer(data=cat_payload(breed, breeder, birth_date=future))

    assert not serializer.is_valid()
    assert "birth_date" in serializer.errors


def test_pedigree_endpoint(api, breed, breeder, make_cat):
    grandmother = make_cat(breed, breeder, "Grandma", Cat.Sex.FEMALE, date(2018, 1, 1))
    mother = make_cat(
        breed, breeder, "Mama", Cat.Sex.FEMALE, date(2020, 1, 1), mother=grandmother
    )
    child = make_cat(
        breed, breeder, "Baby", Cat.Sex.FEMALE, date(2024, 1, 1), mother=mother
    )

    response = api.get(f"/api/cats/{child.pk}/pedigree/")

    assert response.status_code == 200
    assert response.data["name"] == "Baby"
    assert response.data["mother"]["name"] == "Mama"
    assert response.data["mother"]["mother"]["name"] == "Grandma"


def test_alumni_endpoint(api, breed, breeder, make_cat):
    make_cat(breed, breeder, "Available", Cat.Sex.FEMALE, date(2024, 1, 1))
    sold = make_cat(
        breed, breeder, "Sold", Cat.Sex.MALE, date(2023, 1, 1), status=Cat.Status.SOLD
    )

    response = api.get(f"/api/breeders/{breeder.pk}/alumni/")

    assert response.status_code == 200
    assert [cat["id"] for cat in response.data] == [sold.pk]


def _tree_ids(node):
    ids = [node["id"]]
    for child in node["children"]:
        ids.extend(_tree_ids(child))
    return ids


def test_breeder_pedigrees_two_families(api, breed, breeder, make_cat):
    mother = make_cat(breed, breeder, "Maya", Cat.Sex.FEMALE, date(2020, 1, 1))
    make_cat(breed, breeder, "Luna", Cat.Sex.FEMALE, date(2024, 1, 1), mother=mother)
    father = make_cat(breed, breeder, "Tom", Cat.Sex.MALE, date(2020, 1, 1))
    make_cat(breed, breeder, "Mars", Cat.Sex.MALE, date(2024, 1, 1), father=father)

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    families = response.data["families"]
    assert len(families) == 2
    assert [[root["name"] for root in family["roots"]] for family in families] == [
        ["Maya"],
        ["Tom"],
    ]


def test_breeder_pedigrees_shared_parents(api, breed, breeder, make_cat):
    mother = make_cat(breed, breeder, "Mimi", Cat.Sex.FEMALE, date(2020, 1, 1))
    father = make_cat(breed, breeder, "Leo", Cat.Sex.MALE, date(2020, 1, 1))
    make_cat(
        breed,
        breeder,
        "Kit",
        Cat.Sex.FEMALE,
        date(2024, 1, 1),
        mother=mother,
        father=father,
    )
    make_cat(
        breed,
        breeder,
        "Pal",
        Cat.Sex.MALE,
        date(2024, 1, 1),
        mother=mother,
        father=father,
    )

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    families = response.data["families"]
    assert len(families) == 1
    family = families[0]
    assert [root["id"] for root in family["roots"]] == [mother.pk]
    ids = _tree_ids(family["trees"][0])
    assert len(ids) == len(set(ids))
    assert mother.pk in ids
    assert father.pk not in ids
    assert all(
        child["father"]["id"] == father.pk for child in family["trees"][0]["children"]
    )


def test_breeder_pedigrees_include_sold(api, breed, breeder, make_cat):
    sold = make_cat(
        breed, breeder, "Sold", Cat.Sex.MALE, date(2023, 1, 1), status=Cat.Status.SOLD
    )

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    family = response.data["families"][0]
    assert family["cats_count"] == 1
    assert _tree_ids(family["trees"][0]) == [sold.pk]


def test_breeder_pedigrees_external_ancestor_is_reference_only(
    api, breed, breeder, other_breeder, make_cat
):
    great_grandmother = make_cat(
        breed, other_breeder, "Great-grandma", Cat.Sex.FEMALE, date(2016, 1, 1)
    )
    grandmother = make_cat(
        breed,
        other_breeder,
        "Grandma",
        Cat.Sex.FEMALE,
        date(2018, 1, 1),
        mother=great_grandmother,
    )
    child = make_cat(
        breed, breeder, "Baby", Cat.Sex.FEMALE, date(2024, 1, 1), mother=grandmother
    )

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    (family,) = response.data["families"]
    assert [root["id"] for root in family["roots"]] == [child.pk]
    (tree,) = family["trees"]
    assert _tree_ids(tree) == [child.pk]
    assert tree["mother"]["id"] == grandmother.pk
    assert family["cats_count"] == 1
    assert tree["breeder_id"] == breeder.pk
    assert tree["mother"]["breeder_id"] == other_breeder.pk


def test_breeder_pedigrees_group_siblings_with_shared_external_parent(
    api, breed, breeder, other_breeder, make_cat
):
    external_father = make_cat(
        breed, other_breeder, "Outside Dad", Cat.Sex.MALE, date(2018, 1, 1)
    )
    first = make_cat(
        breed,
        breeder,
        "First",
        Cat.Sex.FEMALE,
        date(2022, 1, 1),
        father=external_father,
    )
    second = make_cat(
        breed, breeder, "Second", Cat.Sex.MALE, date(2023, 1, 1), father=external_father
    )

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    (family,) = response.data["families"]
    assert {root["id"] for root in family["roots"]} == {first.pk, second.pk}
    assert len(family["trees"]) == 2
    ids = []
    for tree in family["trees"]:
        ids.extend(_tree_ids(tree))
    assert set(ids) == {first.pk, second.pk}
    assert all(tree["father"]["id"] == external_father.pk for tree in family["trees"])
    assert family["cats_count"] == 2


def test_breeder_pedigrees_external_grandparents_do_not_create_family(
    api, breed, breeder, other_breeder, make_cat
):
    external_grandma = make_cat(
        breed, other_breeder, "Grandma", Cat.Sex.FEMALE, date(2016, 1, 1)
    )
    external_grandpa = make_cat(
        breed, other_breeder, "Grandpa", Cat.Sex.MALE, date(2016, 1, 1)
    )
    make_cat(
        breed,
        other_breeder,
        "Uncle",
        Cat.Sex.MALE,
        date(2019, 1, 1),
        mother=external_grandma,
        father=external_grandpa,
    )

    mother = make_cat(breed, breeder, "Mother", Cat.Sex.FEMALE, date(2020, 1, 1))
    father = make_cat(
        breed,
        breeder,
        "Father",
        Cat.Sex.MALE,
        date(2020, 1, 1),
        mother=external_grandma,
        father=external_grandpa,
    )
    daughter = make_cat(
        breed,
        breeder,
        "Daughter",
        Cat.Sex.FEMALE,
        date(2024, 1, 1),
        mother=mother,
        father=father,
    )

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    (family,) = response.data["families"]
    assert [root["id"] for root in family["roots"]] == [mother.pk]
    (tree,) = family["trees"]
    assert _tree_ids(tree) == [mother.pk, daughter.pk]
    assert tree["children"][0]["father"]["id"] == father.pk
    assert family["cats_count"] == 3
    assert family["generations"] == 2


def test_breeder_pedigrees_unknown_breeder(api):
    response = api.get("/api/breeders/999999/pedigrees/")

    assert response.status_code == 404


def test_breeder_pedigrees_survives_cycle(api, breed, breeder, make_cat):
    first = make_cat(breed, breeder, "A", Cat.Sex.FEMALE, date(2020, 1, 1))
    second = make_cat(
        breed, breeder, "B", Cat.Sex.FEMALE, date(2021, 1, 1), mother=first
    )
    Cat.objects.filter(pk=first.pk).update(mother_id=second.pk)

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    assert len(response.data["families"]) == 1


def test_breeder_pedigrees_max_depth_one(api, breed, breeder, make_cat):
    g0 = make_cat(breed, breeder, "Gen 0", Cat.Sex.FEMALE, date(2018, 1, 1))
    g1 = make_cat(breed, breeder, "Gen 1", Cat.Sex.FEMALE, date(2019, 1, 1), mother=g0)
    g2 = make_cat(breed, breeder, "Gen 2", Cat.Sex.FEMALE, date(2020, 1, 1), mother=g1)
    g3 = make_cat(breed, breeder, "Gen 3", Cat.Sex.FEMALE, date(2021, 1, 1), mother=g2)

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/?max_depth=1")

    assert response.status_code == 200
    family = response.data["families"][0]
    assert family["generations"] == 1
    assert _tree_ids(family["trees"][0]) == [g3.pk]


def test_breeder_pedigrees_max_depth_two(api, breed, breeder, make_cat):
    g0 = make_cat(breed, breeder, "Gen 0", Cat.Sex.FEMALE, date(2018, 1, 1))
    g1 = make_cat(breed, breeder, "Gen 1", Cat.Sex.FEMALE, date(2019, 1, 1), mother=g0)
    g2 = make_cat(breed, breeder, "Gen 2", Cat.Sex.FEMALE, date(2020, 1, 1), mother=g1)
    g3 = make_cat(breed, breeder, "Gen 3", Cat.Sex.FEMALE, date(2021, 1, 1), mother=g2)

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/?max_depth=2")

    assert response.status_code == 200
    family = response.data["families"][0]
    assert family["generations"] == 2
    assert _tree_ids(family["trees"][0]) == [g2.pk, g3.pk]


def test_breeder_pedigrees_max_depth_default(api, breed, breeder, make_cat):
    g0 = make_cat(breed, breeder, "Gen 0", Cat.Sex.FEMALE, date(2018, 1, 1))
    g1 = make_cat(breed, breeder, "Gen 1", Cat.Sex.FEMALE, date(2019, 1, 1), mother=g0)
    g2 = make_cat(breed, breeder, "Gen 2", Cat.Sex.FEMALE, date(2020, 1, 1), mother=g1)

    response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/")

    assert response.status_code == 200
    family = response.data["families"][0]
    assert family["generations"] == 3
    assert _tree_ids(family["trees"][0]) == [g0.pk, g1.pk, g2.pk]


def test_breeder_pedigrees_invalid_max_depth(api, breed, breeder, make_cat):
    make_cat(breed, breeder, "Only cat", Cat.Sex.FEMALE, date(2020, 1, 1))

    for value in ("abc", "0", "51"):
        response = api.get(f"/api/breeders/{breeder.pk}/pedigrees/?max_depth={value}")
        assert response.status_code == 400

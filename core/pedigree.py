"""Pure helpers for building breeder family trees."""

from collections import defaultdict
from datetime import date


def _birth_order(cat):
    return (cat.birth_date or date.max, cat.pk)


def _cat_reference(cat):
    if cat is None:
        return None
    return {
        "id": cat.pk,
        "name": cat.name,
        "sex": cat.sex,
        "breed": cat.breed.name,
        "photo_url": cat.photo_url,
        "status": cat.status,
        "birth_date": cat.birth_date,
        "breeder_id": cat.breeder_id,
    }


def _tree_levels(tree):
    levels = []
    generation = [tree]
    while generation:
        levels.append(generation)
        generation = [child for node in generation for child in node["children"]]
    return levels


def _collect_breeder_ids(node, breeder_ids, found):
    if node["id"] in breeder_ids:
        found.add(node["id"])
    for parent in (node["mother"], node["father"]):
        if parent and parent["id"] in breeder_ids:
            found.add(parent["id"])
    for child in node["children"]:
        _collect_breeder_ids(child, breeder_ids, found)


def build_family_tree(breeder_cats, max_depth=None):
    """
    Group breeder cats into families and build one nested tree per family.

    Only breeder cats become nodes/roots. External parents stay as
    mother/father references in nodes, but do not become separate trees.
    Direct shared external parents group cats into one family.
    """
    breeder_cats = list(breeder_cats)
    by_id = {cat.pk: cat for cat in breeder_cats}
    breeder_ids = set(by_id)

    ids = {pk: pk for pk in by_id}
    children = defaultdict(list)
    external_groups = defaultdict(list)

    def find(pk):
        while ids[pk] != pk:
            ids[pk] = ids[ids[pk]]
            pk = ids[pk]
        return pk

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            ids[rb] = ra

    for cat in breeder_cats:
        for pid in (cat.mother_id, cat.father_id):
            if pid in breeder_ids:
                union(cat.pk, pid)
            elif pid is not None:
                external_groups[pid].append(cat.pk)

    for group in external_groups.values():
        first = group[0]
        for other in group[1:]:
            union(first, other)

    for cat in breeder_cats:
        mother = by_id.get(cat.mother_id)
        father = by_id.get(cat.father_id)
        primary = mother or father
        if primary is not None:
            children[primary.pk].append(cat)

    components = defaultdict(list)
    for pk, cat in by_id.items():
        components[find(pk)].append(cat)

    def build_node(cat, visited):
        visited.add(cat.pk)
        node = _cat_reference(cat)
        node["mother"] = _cat_reference(cat.mother)
        node["father"] = _cat_reference(cat.father)
        node["children"] = []
        for child in sorted(children.get(cat.pk, []), key=_birth_order):
            if child.pk not in visited:
                node["children"].append(build_node(child, visited))
        return node

    families = []
    for members in components.values():
        members = sorted(members, key=_birth_order)
        roots = [
            cat
            for cat in members
            if cat.mother_id not in breeder_ids and cat.father_id not in breeder_ids
        ]
        if not roots:
            roots = [members[0]]

        visited = set()
        built = []
        for root in roots:
            if root.pk in visited:
                continue
            built.append(build_node(root, visited))

        referenced = set()
        for tree in built:
            refs = set()
            _collect_breeder_ids(tree, breeder_ids, refs)
            refs.discard(tree["id"])
            referenced.update(refs)

        trees = []
        cats_count_ids = set()
        generations = 0
        for tree in built:
            if not tree["children"] and len(members) > 1 and tree["id"] in referenced:
                continue
            levels = _tree_levels(tree)
            if max_depth is not None:
                levels = levels[-max_depth:]
            trees.extend(levels[0])
            for level in levels:
                for node in level:
                    cats_count_ids.add(node["id"])
                    for parent in (node["mother"], node["father"]):
                        if parent and parent["id"] in breeder_ids:
                            cats_count_ids.add(parent["id"])
            generations = max(generations, len(levels))

        if not trees:
            continue

        families.append(
            {
                "id": min(tree["id"] for tree in trees),
                "roots": [_cat_reference(by_id[tree["id"]]) for tree in trees],
                "trees": trees,
                "cats_count": len(cats_count_ids),
                "generations": generations,
            }
        )

    return sorted(families, key=lambda family: family["id"])

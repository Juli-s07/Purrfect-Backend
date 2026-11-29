"""Pure helpers for building breeder family trees."""

from collections import defaultdict
from datetime import date


def _sort_key(cat):
    return (getattr(cat, "birth_date", None) or date.max, cat.pk)


def _reference(cat):
    if cat is None:
        return None
    return {
        "id": cat.pk,
        "name": cat.name,
        "sex": cat.sex,
        "breed": cat.breed.name,
        "photo_url": cat.photo_url,
        "status": cat.status,
        "birth_date": getattr(cat, "birth_date", None),
    }


def _node(cat, mother, father):
    node = _reference(cat)
    node["mother"] = _reference(mother)
    node["father"] = _reference(father)
    node["children"] = []
    return node


_ROOT_FIELDS = ("id", "name", "sex", "breed", "photo_url", "status", "birth_date")


def _reference_from_node(node):
    return {field: node[field] for field in _ROOT_FIELDS}


def _copy_subtree(node):
    return {
        "id": node["id"],
        "name": node["name"],
        "sex": node["sex"],
        "breed": node["breed"],
        "photo_url": node["photo_url"],
        "status": node["status"],
        "birth_date": node["birth_date"],
        "mother": node["mother"],
        "father": node["father"],
        "children": [_copy_subtree(child) for child in node["children"]],
    }


def _slice_tree(node, level, threshold):
    if level < threshold:
        kept = []
        for child in node["children"]:
            kept.extend(_slice_tree(child, level + 1, threshold))
        return kept
    return [_copy_subtree(node)]


def build_family_tree(cats, max_depth=None):
    """
    Group cats into families and build one nested tree per family.

    The mother is the main branch; a father from the same family is kept
    as a reference on the child, so a cat is never duplicated in the tree.
    """
    cats = list(cats)
    by_id = {cat.pk: cat for cat in cats}
    if not by_id:
        return []

    ids = {}
    parents = {}
    children = defaultdict(list)

    def find(pk):
        while ids[pk] != pk:
            ids[pk] = ids[ids[pk]]
            pk = ids[pk]
        return pk

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            ids[rb] = ra

    for cat in cats:
        ids[cat.pk] = cat.pk

    for cat in cats:
        mother = by_id.get(getattr(cat, "mother_id", None))
        father = by_id.get(getattr(cat, "father_id", None))
        parents[cat.pk] = (mother, father)
        for parent in (mother, father):
            if parent is not None:
                union(cat.pk, parent.pk)
        if mother is not None:
            primary = mother
        elif getattr(cat, "mother_id", None) is None:
            primary = father
        else:
            primary = None
        if primary is not None:
            children[primary.pk].append(cat)

    components = defaultdict(list)
    for pk, cat in by_id.items():
        components[find(pk)].append(cat)

    def node(cat, depth, visited):
        result = _node(cat, *parents[cat.pk])
        for child in sorted(children.get(cat.pk, []), key=_sort_key):
                if child.pk in visited:
                    continue
                visited.add(child.pk)
                result["children"].append(node(child, depth + 1, visited))
        return result

    def depth_of(result):
        if not result["children"]:
            return 1
        return 1 + max(depth_of(child) for child in result["children"])

    def count_nodes(result):
        return 1 + sum(count_nodes(child) for child in result["children"])
    families = []
    for members in components.values():
        members = sorted(members, key=_sort_key)
        member_ids = {cat.pk for cat in members}
        roots = [
            cat for cat in members
            if getattr(cat, "mother_id", None) not in member_ids
        ]
        if not roots:
            roots = [members[0]]
        roots = sorted(roots, key=_sort_key)

        visited = set()
        full_trees = []
        roots_with_trees = []
        for root in roots:
            if root.pk in visited:
                continue
            visited.add(root.pk)
            tree = node(root, 0, visited)
            # Корінь без дітей у родині з кількох котів це батько,
            # який уже показаний посиланням у вузлі дитини
            if not tree["children"] and len(members) > 1:
                continue
            full_trees.append(tree)
            roots_with_trees.append(root)

        if max_depth is None:
            sliced_trees = full_trees
            sliced_roots = [_reference(root) for root in roots_with_trees]
        else:
            sliced_trees = []
            sliced_roots = []
            for root, tree in zip(roots_with_trees, full_trees):
                max_level = depth_of(tree) - 1
                if max_depth >= max_level + 1:
                    sliced_trees.append(tree)
                    sliced_roots.append(_reference(root))
                else:
                    threshold = max_level - max_depth + 1
                    sliced = _slice_tree(tree, 0, threshold)
                    sliced_trees.extend(sliced)
                    sliced_roots.extend(
                        _reference_from_node(node) for node in sliced)

        families.append({
            "id": min(root["id"] for root in sliced_roots),
            "roots": sliced_roots,
            "trees": sliced_trees,
            "cats_count": sum(count_nodes(tree) for tree in sliced_trees),
            "generations": max(
                (depth_of(tree) for tree in sliced_trees), default=1),
        })

    return sorted(families, key=lambda family: family["id"])

"""Generate gateway configs from the anonymizer-gateway ontology.

The ontology (T-Box) is the single source of vocabulary truth; recognizer
registry, routing table, and vault ACL are derived views. Hand-editing the
generated files is a process violation — regenerate instead.
"""

from pathlib import Path

import yaml


def load_ontology(path: str | Path) -> dict:
    data = yaml.safe_load(Path(path).read_text())
    data["_classes"] = {c["id"]: c for c in data["classes"]}
    return data


def _parents(cls: dict) -> list[str]:
    is_a = cls.get("is_a")
    if is_a is None:
        return []
    return is_a if isinstance(is_a, list) else [is_a]


def descendants(onto: dict, root: str) -> set[str]:
    children: dict[str, list[str]] = {}
    for c in onto["classes"]:
        for p in _parents(c):
            children.setdefault(p, []).append(c["id"])
    out: set[str] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        for ch in children.get(node, []):
            if ch not in out:
                out.add(ch)
                stack.append(ch)
    return out


def entity_leaves(onto: dict) -> list[str]:
    """Concrete entity classes: descendants of entity_class with no children."""
    desc = descendants(onto, "entity_class")
    have_children = {p for c in onto["classes"] for p in _parents(c)}
    return sorted(d for d in desc if d not in have_children)


def edges_for(onto: dict, relation: str) -> list[tuple[str, str]]:
    return [(s, o) for s, r, o in onto["edges"] if r == relation]


def generate_recognizer_registry(onto: dict) -> dict[str, str]:
    """entity leaf -> detection method. One method per entity (B1 layering is
    runtime behavior; the registry binds the primary detector)."""
    detected = dict(edges_for(onto, "detected_by"))
    return {leaf: detected.get(leaf) for leaf in entity_leaves(onto)}


def generate_routing(onto: dict) -> dict:
    tiers = {}
    for tier_id in descendants(onto, "data_tier"):
        cls = onto["_classes"][tier_id]
        tiers[tier_id] = {
            "rank": cls["attrs"]["rank"],
            "routes": sorted(o for s, o in edges_for(onto, "allows_route") if s == tier_id),
        }
    floors = dict(edges_for(onto, "implies_min_tier"))
    entity_tiers = dict(edges_for(onto, "implies_tier"))
    return {"tiers": tiers, "use_case_floors": floors, "entity_tiers": entity_tiers}


def generate_vault_acl(onto: dict) -> dict[str, list[str]]:
    acl: dict[str, list[str]] = {leaf: [] for leaf in entity_leaves(onto)}
    for entity, role in edges_for(onto, "reidentifiable_by"):
        acl[entity].append(role)
    return {e: sorted(r) for e, r in acl.items()}


def write_configs(onto_path: str | Path, out_dir: str | Path) -> None:
    onto = load_ontology(onto_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    header = "# GENERATED from ontology.yaml — do not hand-edit; regenerate.\n"
    for name, data in [
        ("recognizer_registry.yaml", generate_recognizer_registry(onto)),
        ("routing.yaml", generate_routing(onto)),
        ("vault_acl.yaml", generate_vault_acl(onto)),
    ]:
        (out / name).write_text(header + yaml.safe_dump(data, sort_keys=True))


if __name__ == "__main__":
    root = Path(__file__).parent.parent.parent
    write_configs(root / "ontology" / "ontology.yaml", root / "config")
    print("configs regenerated in config/")

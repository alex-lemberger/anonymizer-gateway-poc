"""Tier classification + route permission from the generated routing table.

CQ6: governing tier = max rank over detected entity classes.
CQ11: use-case floor lifts the governing tier regardless of content.
"""

from pathlib import Path

import yaml

CONFIG = Path(__file__).parent.parent.parent / "config" / "routing.yaml"


def load_routing(path: str | Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text())


def governing_tier(entities: list[str], use_case: str, routing: dict) -> str:
    tiers = routing["tiers"]
    candidates = [routing["use_case_floors"][use_case]]
    candidates += [routing["entity_tiers"][e] for e in entities]
    return max(candidates, key=lambda t: tiers[t]["rank"])


def permitted_routes(tier: str, routing: dict) -> list[str]:
    return routing["tiers"][tier]["routes"]

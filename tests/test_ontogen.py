"""Bijection tests: generated configs must mirror the ontology exactly.

This is the load-bearing claim of the advisory set: recognizer registry,
routing table, and vault ACL are generated from ontology.yaml and can never
drift from it. Drift = silent leak.
"""

from pathlib import Path

import pytest
import yaml

from anonymizer_gateway_poc import ontogen

ONTOLOGY = Path(__file__).parent.parent / "ontology" / "ontology.yaml"
PARAMS = Path(__file__).parent.parent / "config" / "recognizer_params.yaml"


@pytest.fixture(scope="module")
def onto():
    return ontogen.load_ontology(ONTOLOGY)


def test_entity_leaves_found(onto):
    leaves = ontogen.entity_leaves(onto)
    assert "iban" in leaves
    assert "client_name" in leaves
    # abstract mid-level classes are not leaves
    assert "structural_entity" not in leaves
    assert "entity_class" not in leaves


def test_registry_bijection(onto):
    """Every entity leaf has exactly one registry entry; every entry is a leaf."""
    registry = ontogen.generate_recognizer_registry(onto)
    leaves = set(ontogen.entity_leaves(onto))
    assert set(registry) == leaves  # both directions at once


def test_cq2_no_undetectable_entity(onto):
    """CQ2: entity classes with no detection method must be the empty set."""
    registry = ontogen.generate_recognizer_registry(onto)
    undetectable = [e for e, m in registry.items() if not m]
    assert undetectable == []


def test_registry_params_cover_all_entities(onto):
    """Every generated registry entry has concrete params (regex/dict/ner map).

    Params are consumer config, but coverage is ontology-gated: an entity in
    the ontology without runtime params fails CI, not the gateway.
    """
    registry = ontogen.generate_recognizer_registry(onto)
    params = yaml.safe_load(PARAMS.read_text())
    missing = sorted(set(registry) - set(params))
    assert missing == []
    stale = sorted(set(params) - set(registry))
    assert stale == []  # params for entities the ontology no longer knows


def test_routing_ranks_and_routes(onto):
    routing = ontogen.generate_routing(onto)
    tiers = routing["tiers"]
    assert tiers["public"]["rank"] == 0
    assert tiers["secret"]["rank"] == 3
    assert tiers["secret"]["routes"] == ["local_model"]
    assert "anonymized_frontier" in tiers["internal"]["routes"]


def test_routing_use_case_floors(onto):
    routing = ontogen.generate_routing(onto)
    floors = routing["use_case_floors"]
    assert floors["credit_scoring"] == "confidential"
    assert floors["internal_productivity"] == "public"


def test_vault_acl_matches_ontology(onto):
    acl = ontogen.generate_vault_acl(onto)
    assert acl["proprietary_method"] == ["breakglass_admin"]
    assert acl["client_name"] == ["compliance_officer"]
    # every entity leaf has an ACL entry
    assert set(acl) == set(ontogen.entity_leaves(onto))

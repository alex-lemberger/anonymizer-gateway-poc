"""Vault/pseudonymization and routing behavior, per decision map C1-C4 + CQ6/CQ11."""

import re

import pytest

from anonymizer_gateway_poc.route import governing_tier, permitted_routes, load_routing
from anonymizer_gateway_poc.transform import Span, Vault, pseudonymize, rehydrate


# ── vault & pseudonyms (C1/C2/C4, threat model T3) ──────────────────────


def test_consistent_pseudonym_within_session():
    vault = Vault(session="s1")
    t1 = vault.placeholder("client_name", "Erika Müller")
    t2 = vault.placeholder("client_name", "Erika Müller")
    t3 = vault.placeholder("client_name", "Hans Weber")
    assert t1 == t2
    assert t1 != t3


def test_placeholder_namespace_unguessable():
    """T3 hardening: no sequential CLIENT_A/B/C — random suffix required."""
    vault = Vault(session="s1")
    ph = vault.placeholder("client_name", "Erika Müller")
    assert re.fullmatch(r"\[CLIENT_NAME_[0-9a-f]{8}\]", ph)


def test_pseudonymize_replaces_spans():
    vault = Vault(session="s1")
    text = "Kundin Erika Müller, IBAN DE44500105175407324931."
    spans = [
        Span("client_name", 7, 19),
        Span("iban", 26, 48),
    ]
    out = pseudonymize(text, spans, vault)
    assert "Erika Müller" not in out
    assert "DE44500105175407324931" not in out
    assert out.count("[") == 2


def test_rehydrate_strict_roundtrip():
    vault = Vault(session="s1")
    ph = vault.placeholder("client_name", "Erika Müller")
    assert rehydrate(f"Antwort für {ph}.", vault) == "Antwort für Erika Müller."


def test_rehydrate_unknown_placeholder_rendered_unresolved():
    """T3: hallucinated placeholder must NOT bind — visible marker instead."""
    vault = Vault(session="s1")
    vault.placeholder("client_name", "Erika Müller")
    out = rehydrate("Antwort für [CLIENT_NAME_deadbeef].", vault)
    assert out == "Antwort für [unresolved reference]."


def test_rehydrate_cross_session_denied():
    """C2: mappings are session-scoped."""
    v1 = Vault(session="s1")
    ph = v1.placeholder("client_name", "Erika Müller")
    v2 = Vault(session="s2")
    assert "Erika Müller" not in rehydrate(f"Hallo {ph}", v2)


# ── routing (CQ6 max rule + CQ11 use-case floor) ────────────────────────


@pytest.fixture(scope="module")
def routing():
    return load_routing()


def test_governing_tier_max_rule(routing):
    # monetary_amount=internal, client_name=confidential → confidential
    tier = governing_tier(["monetary_amount", "client_name"], "internal_productivity", routing)
    assert tier == "confidential"


def test_use_case_floor_lifts_public_data(routing):
    """Reg-doc point: public-data prompt in credit scoring is still high-risk."""
    assert governing_tier([], "credit_scoring", routing) == "confidential"
    assert governing_tier([], "internal_productivity", routing) == "public"


def test_permitted_routes_secret_local_only(routing):
    tier = governing_tier(["proprietary_method"], "internal_productivity", routing)
    assert tier == "secret"
    assert permitted_routes(tier, routing) == ["local_model"]

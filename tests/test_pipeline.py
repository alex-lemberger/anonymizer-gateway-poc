"""E2E pipeline behavior with the deterministic mock backend."""

from anonymizer_gateway_poc.pipeline import process

TEXT = (
    "Kundin Erika Müller (Police VS-21-445566) erhält 1.250,00 EUR "
    "auf IBAN DE44500105175407324931."
)


def test_egress_contains_no_raw_entities():
    r = process(TEXT, allow_network=False)
    for secret in ["Erika Müller", "VS-21-445566", "DE44500105175407324931"]:
        assert secret not in r.transformed


def test_rehydrated_response_restores_entities():
    r = process(TEXT, allow_network=False)
    assert r.backend == "mock"
    assert "[unresolved reference]" not in r.response
    assert "Erika Müller" in r.response  # mock echoes placeholders → restored


def test_tier_and_routes():
    r = process(TEXT, allow_network=False)
    assert r.tier == "confidential"
    assert set(r.routes) == {"local_model", "pinned_cloud"}


def test_use_case_floor_applies_end_to_end():
    r = process("Bitte allgemeine Marktlage zusammenfassen.", use_case="credit_scoring",
                allow_network=False)
    assert r.tier == "confidential"

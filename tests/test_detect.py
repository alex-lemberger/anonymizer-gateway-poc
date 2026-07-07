"""German detection through Presidio, recognizers instantiated from the
ontology-generated registry + runtime params."""

import pytest

from anonymizer_gateway_poc.detect import build_analyzer, detect

TEXT = (
    "Kundin Erika Müller (geboren 14.03.1985) meldet einen Schaden zu "
    "Vertrag KV1234567, Police VS-21-445566. Erstattung von 1.250,00 EUR "
    "auf IBAN DE44500105175407324931. Betrifft Projekt Adler und den "
    "Tarif PrivatSchutz Plus."
)


@pytest.fixture(scope="module")
def analyzer():
    return build_analyzer()


def test_structural_entities_detected(analyzer):
    found = {s.entity for s in detect(TEXT, analyzer)}
    assert {"iban", "policy_number", "contract_id", "monetary_amount", "date_of_birth"} <= found


def test_dictionary_entities_detected(analyzer):
    found = {s.entity for s in detect(TEXT, analyzer)}
    assert {"project_codename", "product_name"} <= found


def test_ner_person_detected(analyzer):
    spans = detect(TEXT, analyzer)
    names = [TEXT[s.start : s.end] for s in spans if s.entity == "client_name"]
    assert any("Müller" in n for n in names)


def test_llm_detector_standin(analyzer):
    spans = detect("Unsere interne Tarifierungsformel gewichtet Risiken.", analyzer)
    assert "proprietary_method" in {s.entity for s in spans}

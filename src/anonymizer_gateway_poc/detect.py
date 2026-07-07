"""Presidio-based German detection, built from the generated recognizer
registry (ontology-derived) + recognizer_params.yaml (runtime config).

The registry decides WHICH entity classes exist and their primary method;
this module instantiates the concrete Presidio recognizers for them. An
entity in the ontology with no params here fails the bijection test in CI.
"""

from pathlib import Path

import yaml
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import IbanRecognizer, SpacyRecognizer

from anonymizer_gateway_poc.transform import Span

ROOT = Path(__file__).parent.parent.parent
PARAMS = ROOT / "config" / "recognizer_params.yaml"

# Presidio entity_type (upper) ↔ our ontology entity ids (lower snake)
_NER_TARGET = "client_name"  # PoC: PERSON maps to client_name (see params note)


def build_analyzer(params_path: str | Path = PARAMS) -> AnalyzerEngine:
    params = yaml.safe_load(Path(params_path).read_text())

    nlp_engine = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "de", "model_name": "de_core_news_md"}],
        }
    ).create_engine()

    registry = RecognizerRegistry(supported_languages=["de"])

    for entity, cfg in params.items():
        kind = cfg["kind"]
        entity_type = entity.upper()
        if kind == "regex":
            registry.add_recognizer(
                PatternRecognizer(
                    supported_entity=entity_type,
                    supported_language="de",
                    patterns=[Pattern(entity, cfg["pattern"], cfg["score"])],
                    context=cfg.get("context"),
                )
            )
        elif kind == "dictionary":
            registry.add_recognizer(
                PatternRecognizer(
                    supported_entity=entity_type,
                    supported_language="de",
                    deny_list=cfg["terms"],
                )
            )
        elif kind == "llm_detector":
            # PoC stand-in: keyword deny-list; production = local-LLM pass (B1)
            registry.add_recognizer(
                PatternRecognizer(
                    supported_entity=entity_type,
                    supported_language="de",
                    deny_list=cfg["keywords"],
                )
            )
        elif kind == "builtin_iban":
            registry.add_recognizer(IbanRecognizer(supported_language="de"))
        elif kind == "ner":
            pass  # handled once via SpacyRecognizer below
        else:
            raise ValueError(f"unknown recognizer kind: {kind}")

    registry.add_recognizer(SpacyRecognizer(supported_language="de"))

    return AnalyzerEngine(nlp_engine=nlp_engine, registry=registry, supported_languages=["de"])


def detect(text: str, analyzer: AnalyzerEngine) -> list[Span]:
    results = analyzer.analyze(text=text, language="de")
    spans: list[Span] = []
    for r in results:
        if r.entity_type == "PERSON":
            spans.append(Span(_NER_TARGET, r.start, r.end))
        elif r.entity_type == "IBAN_CODE":
            spans.append(Span("iban", r.start, r.end))
        elif r.entity_type.lower() in _known_entities():
            spans.append(Span(r.entity_type.lower(), r.start, r.end))
    return spans


def _known_entities() -> set[str]:
    return set(yaml.safe_load(PARAMS.read_text()))

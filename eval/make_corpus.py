"""Deterministic synthetic German eval corpus with gold entity spans.

Template-based so offsets are recorded at build time (hand-labeled offsets
are the classic corpus bug). Includes an easy and a hard stratum per the
eval-methodology doc: inflected names, spaced IBANs, context-free dates.
"""

import json
import random
from pathlib import Path

OUT = Path(__file__).parent / "corpus.jsonl"

NAMES = [
    "Erika Müller", "Hans Weber", "Sabine Vogel", "Jürgen Schneider",
    "Anna-Lena Hoffmann", "Karl-Heinz Große", "Fatma Yilmaz", "Peter Brandt",
]
# valid-checksum German test IBANs
IBANS = [
    "DE44500105175407324931", "DE89370400440532013000",
    "DE02120300000000202051", "DE44100000000000000012",
]
CODENAMES = ["Projekt Adler", "Projekt Kondor", "Morgenstern"]
PRODUCTS = ["PrivatSchutz Plus", "KfzFlex", "VitalSecure 2.0"]
METHODS = ["Tarifierungsformel", "Scoringmodell", "Berechnungslogik"]

EASY_TEMPLATES = [
    "Kundin {client_name} meldet einen Schaden zur Police {policy_number}.",
    "Vertrag {contract_id} von {client_name}: Erstattung {monetary_amount} auf {iban}.",
    "{client_name}, geboren {date_of_birth}, fragt nach dem Tarif {product_name}.",
    "Im Rahmen von {codename} wurde die Police {policy_number} geprüft.",
    "Bitte {monetary_amount} an {iban} überweisen, Referenz {contract_id}.",
    "Die {method} für {product_name} wurde von {client_name} angefragt.",
    "Schadensmeldung: {client_name} ({date_of_birth}), Police {policy_number}, Summe {monetary_amount}.",
]

# hard stratum: inflection, no context words, mid-sentence dictionary hits
HARD_TEMPLATES = [
    "Laut {client_name}s Aussage ist der Vertrag {contract_id} strittig.",
    "Am {date_of_birth} wurde nichts vermerkt, dennoch zahlt {client_name}.",
    "Die Unterlagen zu {codename} enthalten die {method} im Anhang.",
    "Rückfrage von {client_name} wegen {monetary_amount} — siehe {policy_number}.",
]

FIELD_TO_ENTITY = {
    "client_name": "client_name",
    "iban": "iban",
    "policy_number": "policy_number",
    "contract_id": "contract_id",
    "date_of_birth": "date_of_birth",
    "monetary_amount": "monetary_amount",
    "codename": "project_codename",
    "product_name": "product_name",
    "method": "proprietary_method",
}


def _values(rng: random.Random) -> dict[str, str]:
    return {
        "client_name": rng.choice(NAMES),
        "iban": rng.choice(IBANS),
        "policy_number": f"VS-{rng.randint(10, 99)}-{rng.randint(100000, 999999)}",
        "contract_id": f"KV{rng.randint(1000000, 9999999)}",
        "date_of_birth": f"{rng.randint(1, 28):02d}.{rng.randint(1, 12):02d}.{rng.randint(1950, 2005)}",
        "monetary_amount": f"{rng.randint(1, 20)}.{rng.randint(100, 999)},00 EUR",
        "codename": rng.choice(CODENAMES),
        "product_name": rng.choice(PRODUCTS),
        "method": rng.choice(METHODS),
    }


def render(template: str, values: dict[str, str], stratum: str) -> dict:
    text, labels, cursor = "", [], 0
    remaining = template
    while "{" in remaining:
        pre, rest = remaining.split("{", 1)
        field, remaining = rest.split("}", 1)
        text += pre
        start = len(text)
        text += values[field]
        labels.append(
            {"entity": FIELD_TO_ENTITY[field], "start": start, "end": len(text)}
        )
    text += remaining
    return {"text": text, "labels": labels, "stratum": stratum}


def main() -> None:
    rng = random.Random(42)
    docs = []
    for i in range(28):
        docs.append(render(EASY_TEMPLATES[i % len(EASY_TEMPLATES)], _values(rng), "easy"))
    for i in range(12):
        docs.append(render(HARD_TEMPLATES[i % len(HARD_TEMPLATES)], _values(rng), "hard"))
    OUT.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in docs) + "\n")
    print(f"{len(docs)} docs -> {OUT}")


if __name__ == "__main__":
    main()

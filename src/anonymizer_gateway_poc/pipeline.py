"""End-to-end gateway pipeline:

classify (tier = max of entity tiers + use-case floor) → detect →
pseudonymize → route → model → re-hydrate. Secret tier is refused for
non-local routes by construction of the routing table.
"""

import sys
from dataclasses import dataclass

from anonymizer_gateway_poc import llm
from anonymizer_gateway_poc.detect import build_analyzer, detect
from anonymizer_gateway_poc.route import governing_tier, load_routing, permitted_routes
from anonymizer_gateway_poc.transform import Vault, pseudonymize, rehydrate


@dataclass
class GatewayResult:
    tier: str
    routes: list[str]
    entities: list[str]
    transformed: str
    raw_response: str
    response: str
    backend: str


def process(
    text: str,
    use_case: str = "internal_productivity",
    session: str = "demo",
    allow_network: bool = True,
) -> GatewayResult:
    analyzer = build_analyzer()
    routing = load_routing()

    spans = detect(text, analyzer)
    entities = sorted({s.entity for s in spans})
    tier = governing_tier(entities, use_case, routing)
    routes = permitted_routes(tier, routing)

    vault = Vault(session=session)
    transformed = pseudonymize(text, spans, vault)

    # PoC serves every permitted route through the local model; in production
    # each route id maps to a model_endpoint instance (ontology A-Box).
    raw, backend = llm.complete(transformed, allow_network=allow_network)
    return GatewayResult(
        tier=tier,
        routes=routes,
        entities=entities,
        transformed=transformed,
        raw_response=raw,
        response=rehydrate(raw, vault),
        backend=backend,
    )


def main() -> None:
    text = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Kundin Erika Müller (Police VS-21-445566) erhält 1.250,00 EUR "
        "auf IBAN DE44500105175407324931. Bitte Antwortschreiben entwerfen."
    )
    use_case = sys.argv[2] if len(sys.argv) > 2 else "internal_productivity"
    r = process(text, use_case)
    print(f"use case    : {use_case}")
    print(f"entities    : {', '.join(r.entities)}")
    print(f"tier        : {r.tier}  →  routes: {', '.join(r.routes)}")
    print(f"backend     : {r.backend}")
    print(f"\n→ egress (what the model sees):\n{r.transformed}")
    print(f"\n← model raw:\n{r.raw_response}")
    print(f"\n← re-hydrated (what the user sees):\n{r.response}")


if __name__ == "__main__":
    main()

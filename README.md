# anonymizer-gateway-poc

Working proof-of-concept for an LLM anonymizer gateway in a regulated
enterprise (bank/insurance), implementing the architecture from a private
advisory doc set (decision map, threat model, eval methodology).
German-language detect → pseudonymize → LLM → re-hydrate loop with
ontology-generated configuration and a statistics-honest recall evaluation.

```
prompt ─→ detect (Presidio, de) ─→ pseudonymize (vault) ─→ tier/route ─→ LLM
                                                                          │
user ←──────────── re-hydrate (strict, session-scoped) ←──────────────────┘
```

## What it proves (claim → code)

| Advisory claim | Proven where |
|---|---|
| Ontology is load-bearing: recognizer registry / routing table / vault ACL **generated**, never hand-edited; drift fails CI | `ontogen.py`, `tests/test_ontogen.py` (bijection both directions + CQ2 empty-set) |
| Consistent pseudonyms preserve LLM usefulness (C1/C2) | live demo: local 9B model drafts a German customer letter around placeholders; all restored on re-hydration |
| T3 hardening: unguessable placeholder namespace, session-scoped vault, hallucinated placeholders render `[unresolved reference]`, never bind | `transform.py`, `tests/test_transform_route.py` |
| Governing tier = max(entity tiers) with AI-Act use-case floor (CQ6+CQ11): public-data prompt in `credit_scoring` is still confidential | `route.py`, pipeline test |
| Secret tier → `local_model` only, by construction of the generated routing table | `config/routing.yaml` |
| A recall number without n and confidence bound is theater: 100 % point recall on 9/9 classes still **fails** the 0.99 gate at n<300 | `eval/run_eval.py` (exact one-sided 95 % lower bounds) |

## Run

```bash
uv sync && uv run python -m spacy download de_core_news_md
uv run pytest                      # 24 tests
uv run python -m anonymizer_gateway_poc.ontogen    # regenerate configs
uv run python eval/make_corpus.py && uv run python eval/run_eval.py
uv run python -m anonymizer_gateway_poc.pipeline   # E2E demo (ollama or mock)
uv run python -m anonymizer_gateway_poc.pipeline "Bitte Marktlage zusammenfassen." credit_scoring
```

Model backend: local ollama if reachable (`ornith:9b` default — nothing
leaves the machine, which is the point of the local route), deterministic
mock otherwise; tests never need a model server.

## Honest limits (PoC ≠ product)

- **Vault is in-memory** — no HSM, no TTL, no ACL enforcement (the ACL is
  generated and tested, not wired to auth).
- **Presidio 2.2.363 from PyPI predates the June-2026 DE_* recognizer
  pack**; German coverage here is builtin IBAN + custom regex/dictionary +
  spaCy `de_core_news_md` NER. Decision map B2 still applies in full.
- **NER cannot split client vs employee names** — both map to
  `client_name`; disambiguation needs the confidential-tier LLM pass (B1).
- **Corpus is synthetic and tiny (40 docs)** — deliberately: it demonstrates
  the sample-size argument, it does not certify recall. One invalid test
  IBAN was caught by the checksum validator during corpus construction —
  even toy corpora need QA (eval-methodology §3).
- **Placeholder semantics leak through**: in the live demo the model wrote
  "wurden am `[IBAN_…]` verbucht" — grammatically treating an account as a
  date. Pseudonyms preserve reference, not type semantics; C1's
  format-preserving option exists for exactly this.
- No streaming, no D5 response-side scanning, single session, no LiteLLM
  proxy deployment (SDK call only).

## Layout

```
ontology/ontology.yaml      # v0.3.0, copied from the advisory set (source of truth)
config/                     # GENERATED (registry/routing/ACL) + recognizer_params.yaml
src/anonymizer_gateway_poc/ # ontogen, detect, transform, route, llm, pipeline
eval/                       # corpus generator + recall/lower-bound evaluation
tests/                      # 24 tests incl. bijection + T3 hardening
```

"""Per-entity-class recall with one-sided 95% exact lower bounds.

The point (from anonymizer-eval-methodology.md): a recall number without its
n and confidence bound is not accepted. On a corpus this small the bounds
stay far below the 0.99 launch gate even at 100% point recall — that is the
demonstration, not a bug.
"""

import json
import math
from collections import defaultdict
from pathlib import Path

from anonymizer_gateway_poc.detect import build_analyzer, detect

CORPUS = Path(__file__).parent / "corpus.jsonl"
GATE = 0.99


def binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def lower_bound(hits: int, n: int, alpha: float = 0.05) -> float:
    """One-sided (1-alpha) exact Clopper-Pearson lower bound on recall."""
    if hits == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):  # bisect p where P(X >= hits | p) = alpha
        mid = (lo + hi) / 2
        if 1 - binom_cdf(hits - 1, n, mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def overlaps(gold: dict, spans: list, entity: str) -> bool:
    return any(
        s.entity == entity and s.start < gold["end"] and s.end > gold["start"]
        for s in spans
    )


def main() -> None:
    analyzer = build_analyzer()
    stats = defaultdict(lambda: {"n": 0, "hits": 0, "hard_n": 0, "hard_hits": 0})
    for line in CORPUS.read_text().splitlines():
        doc = json.loads(line)
        spans = detect(doc["text"], analyzer)
        for gold in doc["labels"]:
            s = stats[gold["entity"]]
            hit = overlaps(gold, spans, gold["entity"])
            s["n"] += 1
            s["hits"] += hit
            if doc["stratum"] == "hard":
                s["hard_n"] += 1
                s["hard_hits"] += hit

    print(f"{'entity class':<22}{'n':>4}{'miss':>6}{'recall':>8}{'95% LB':>8}  gate≥{GATE}")
    print("-" * 62)
    for entity in sorted(stats):
        s = stats[entity]
        rec = s["hits"] / s["n"]
        lb = lower_bound(s["hits"], s["n"])
        verdict = "PASS" if lb >= GATE else "FAIL (n too small or misses)"
        hard = f" | hard {s['hard_hits']}/{s['hard_n']}" if s["hard_n"] else ""
        print(f"{entity:<22}{s['n']:>4}{s['n']-s['hits']:>6}{rec:>8.2%}{lb:>8.2%}  {verdict}{hard}")
    print(
        "\nNote: even a class at 100% point recall cannot pass the 0.99 gate "
        "below n=300 — the advisory set's sample-size argument, demonstrated."
    )


if __name__ == "__main__":
    main()

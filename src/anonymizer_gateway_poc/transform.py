"""Pseudonymization + session-scoped vault + re-hydration.

Decision map C1/C2/C4 with threat-model T3 hardening: unguessable placeholder
namespace, strict-match re-hydration only for placeholders issued in this
session, unknown placeholders rendered as a visible unresolved marker.
"""

import re
import secrets
from dataclasses import dataclass, field

PLACEHOLDER_RE = re.compile(r"\[([A-Z_]+)_([0-9a-f]{8})\]")
UNRESOLVED = "[unresolved reference]"


@dataclass(frozen=True)
class Span:
    entity: str
    start: int
    end: int


@dataclass
class Vault:
    """In-memory stand-in for the tier-0 vault. Session-scoped by default (C2)."""

    session: str
    _by_value: dict[tuple[str, str], str] = field(default_factory=dict)
    _by_placeholder: dict[str, str] = field(default_factory=dict)

    def placeholder(self, entity: str, value: str) -> str:
        key = (entity, value)
        if key not in self._by_value:
            ph = f"[{entity.upper()}_{secrets.token_hex(4)}]"
            self._by_value[key] = ph
            self._by_placeholder[ph] = value
        return self._by_value[key]

    def resolve(self, placeholder: str) -> str | None:
        return self._by_placeholder.get(placeholder)


def pseudonymize(text: str, spans: list[Span], vault: Vault) -> str:
    """Replace detected spans right-to-left so offsets stay valid."""
    out = text
    for span in sorted(spans, key=lambda s: s.start, reverse=True):
        value = text[span.start : span.end]
        out = out[: span.start] + vault.placeholder(span.entity, value) + out[span.end :]
    return out


def rehydrate(text: str, vault: Vault) -> str:
    """Strict-match re-hydration; unknown placeholders become a visible marker,
    never a silent (or fuzzy-bound) value — wrong-client output is an
    integrity incident, not a cosmetic bug."""

    def _sub(m: re.Match) -> str:
        return vault.resolve(m.group(0)) or UNRESOLVED

    return PLACEHOLDER_RE.sub(_sub, text)

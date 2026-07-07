"""Model call for the local_model / anonymized routes.

litellm → local ollama when reachable (zero cost, nothing leaves the
machine — which is the point of the local route); deterministic mock
otherwise so tests and CI never depend on a running model server.
"""

import httpx

OLLAMA = "http://localhost:11434"
DEFAULT_MODEL = "ollama/ornith:9b"


def ollama_available() -> bool:
    try:
        return httpx.get(f"{OLLAMA}/api/tags", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


def mock_complete(prompt: str) -> str:
    """Echo-style mock that repeats placeholders so re-hydration is exercised."""
    import re

    placeholders = re.findall(r"\[[A-Z_]+_[0-9a-f]{8}\]", prompt)
    ref = f" Bezug: {', '.join(dict.fromkeys(placeholders))}." if placeholders else ""
    return "Anfrage erhalten und geprüft." + ref


def complete(prompt: str, model: str = DEFAULT_MODEL, allow_network: bool = True) -> tuple[str, str]:
    """Returns (response_text, backend). Falls back to mock without a server."""
    if allow_network and ollama_available():
        import litellm

        resp = litellm.completion(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "Antworte kurz auf Deutsch. Platzhalter in eckigen "
                    "Klammern unverändert wiederverwenden.",
                },
                {"role": "user", "content": prompt},
            ],
            api_base=OLLAMA,
            temperature=0,
        )
        return resp.choices[0].message.content, model
    return mock_complete(prompt), "mock"

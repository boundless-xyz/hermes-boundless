"""Boundless model discovery for Hermes. Standard library only, and no Hermes import, so it tests on its own.

Mirrors the OpenClaw and OpenCode plugins (and @boundless.md/setup): the public /api/catalog gives context windows,
prices and capabilities; the key's own /v1/models says which rows that key may call.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Any, Callable

from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    provider_id: str
    display_name: str
    description: str
    base_url: str
    console_url: str
    key_env: str
    base_url_env: str
    console_env: str
    aliases: tuple
    models_dev_id: str
    fallback_models: tuple
    picker_after: str = ""


US = Region(
    provider_id="boundless",
    display_name="Boundless (US)",
    description="Boundless inference, US region: open and frontier models, live model list",
    base_url="https://api.inference.boundless.network/v1",
    console_url="https://inference.boundless.network",
    key_env="BOUNDLESS_API_KEY",
    base_url_env="BOUNDLESS_BASE_URL",
    console_env="BOUNDLESS_CONSOLE",
    aliases=("boundless-us", "boundless-ai", "boundless-inference"),
    models_dev_id="boundless",
    fallback_models=("qwen/qwen4-35b-a3b", "deepseek/deepseek-v4.1-flash-1214", "z-ai/glm-5.3"),
)
EU = Region(
    provider_id="boundless-eu",
    display_name="Boundless (EU)",
    description="Boundless inference, EU region (data stays in the EU): live model list",
    base_url="https://api.eu.inference.boundless.network/v1",
    console_url="https://eu.inference.boundless.network",
    key_env="BOUNDLESS_EU_API_KEY",
    base_url_env="BOUNDLESS_EU_BASE_URL",
    console_env="BOUNDLESS_EU_CONSOLE",
    aliases=("boundless-europe",),
    models_dev_id="",
    fallback_models=("deepseek/deepseek-v4.1-flash-1017",),
    picker_after="boundless",
)
REGIONS = (US, EU)

# Back-compatible names for the US region.
PROVIDER_ID = US.provider_id
KEY_ENV = US.key_env
BASE_URL_ENV = US.base_url_env
DEFAULT_BASE_URL = US.base_url
DEFAULT_CONSOLE = US.console_url
UNKNOWN_CONTEXT_TOKENS = 131_072

# Renamed catalog ids, and the id a key granted before the rename still lists.
LEGACY_IDS = {
    "boundless/deepseek-v4.1-flash-1017-abliterated": "deepseek-v4.1-flash-abliterated",
}

Fetch = Callable[[str, "dict[str, str]", float], Any]


def _unprefixed(model_id: str) -> str:
    return model_id.removeprefix("boundless/")


def _get_json(url: str, headers: dict[str, str], timeout: float) -> Any:
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "hermes-boundless-plugin", **headers})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - https URLs only, set by the caller
        return json.loads(response.read().decode())


def _rows(body: Any) -> list[dict] | None:
    data = body.get("data") if isinstance(body, dict) else None
    return [row for row in data if isinstance(row, dict)] if isinstance(data, list) else None


def _safe(fetch: Fetch, url: str, headers: dict[str, str], timeout: float) -> list[dict] | None:
    try:
        return _rows(fetch(url, headers, timeout))
    except Exception:
        return None


def fetch_catalog(console_url: str = DEFAULT_CONSOLE, timeout: float = 5.0, fetch: Fetch = _get_json) -> list[dict] | None:
    """Public catalog rows, or None when unreachable."""
    return _safe(fetch, console_url.rstrip("/") + "/api/catalog", {}, timeout)


def fetch_listed(api_key: str | None, base_url: str = DEFAULT_BASE_URL, timeout: float = 5.0, fetch: Fetch = _get_json) -> list[str] | None:
    """Ids the key lists at /v1/models, or None with no key, a refused key or an outage."""
    if not api_key:
        return None
    rows = _safe(fetch, base_url.rstrip("/") + "/models", {"Authorization": f"Bearer {api_key}"}, timeout)
    if rows is None:
        return None
    return [row["id"] for row in rows if isinstance(row.get("id"), str)]


def build_ids(catalog: list[dict] | None, listed: list[str] | None) -> list[str] | None:
    """The model ids to offer, or None when both sources are down (the caller falls back to its static list).

    With a key list the key decides (the catalog supplies nothing but retirement info); without one the catalog's
    serving rows are shown. Retiring models stay out; a model the key lists that the catalog never shows stays in.
    """
    live = None if catalog is None else [row for row in catalog if not row.get("retiresAt")]
    if listed is None:
        return None if live is None else [row["id"] for row in live if row.get("serving") is not False and "id" in row]
    if live is None:
        return list(listed)
    out: list[str] = []
    by_base = {_unprefixed(i): i for i in listed}
    for row in live:
        rid = row.get("id")
        if not isinstance(rid, str):
            continue
        legacy = LEGACY_IDS.get(rid)
        match = rid if rid in listed else by_base.get(_unprefixed(rid)) or (by_base.get(_unprefixed(legacy)) if legacy else None)
        if match is not None and match not in out:
            out.append(match)
    known = {_unprefixed(r.get("id", "")) for r in catalog or []}
    out += [i for i in listed if i not in out and _unprefixed(i) not in known]
    return out


def context_length(catalog: list[dict] | None, model: str) -> int | None:
    """Context window of `model` from the catalog (matching the boundless/ alias), or None when the catalog lacks it."""
    for row in catalog or []:
        rid = row.get("id")
        if isinstance(rid, str) and _unprefixed(rid) == _unprefixed(model):
            tokens = row.get("contextTokens")
            if isinstance(tokens, int) and tokens > 0:
                return tokens
    return None

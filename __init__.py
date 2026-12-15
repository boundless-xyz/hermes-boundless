"""Boundless model-provider plugin for Hermes Agent.

Registers two providers, one per Boundless region; they sit together in Hermes's provider picker:
- `boundless`    US: https://api.inference.boundless.network/v1, key BOUNDLESS_API_KEY
- `boundless-eu` EU: https://api.eu.inference.boundless.network/v1, key BOUNDLESS_EU_API_KEY
Each lists the models your key can use in that region, live, with their context windows; models we add or retire
show up with no config change. Keys are per region: create each in that region's console.
"""

import os
import time

from providers import register_provider
from providers.base import ProviderProfile

try:
    from . import catalog as bl
except ImportError:  # loaded outside a package (tests, ad-hoc scripts)
    import catalog as bl

_CACHE_SECONDS = 3600.0
_PICKER_GROUP = ("boundless", "Boundless", "Open and frontier models, US or EU region")


class BoundlessProfile(ProviderProfile):
    """One Boundless region. `console_url` serves the public catalog for that region; `console_env` overrides it."""

    def __init__(self, *, console_url: str, console_env: str, **kwargs):
        super().__init__(**kwargs)
        self._console_url = console_url
        self._console_env = console_env
        self._cache: dict = {"at": 0.0, "rows": None}

    def _catalog_rows(self, timeout: float = 5.0):
        """The region's public catalog, kept for an hour so context lookups on every turn cost no request."""
        now = time.monotonic()
        if self._cache["rows"] is None or now - self._cache["at"] > _CACHE_SECONDS:
            rows = bl.fetch_catalog(os.environ.get(self._console_env) or self._console_url, timeout)
            if rows is None:
                return self._cache["rows"]  # keep the last good copy on an outage
            self._cache.update(at=now, rows=rows)
        return self._cache["rows"]

    def fetch_models(self, *, api_key=None, base_url=None, timeout=8.0):
        listed = bl.fetch_listed(api_key, base_url or self.base_url, timeout)
        return bl.build_ids(self._catalog_rows(timeout=timeout), listed)  # None: Hermes uses fallback_models

    def live_context_length(self, model, *, api_key="", base_url=""):
        return bl.context_length(self._catalog_rows(), model)

    def get_model_context_length(self, model):
        return bl.context_length(self._cache["rows"], model)


for region in bl.REGIONS:
    register_provider(
        BoundlessProfile(
            console_url=region.console_url,
            console_env=region.console_env,
            name=region.provider_id,
            aliases=region.aliases,
            display_name=region.display_name,
            description=region.description,
            signup_url=region.console_url,
            env_vars=(region.key_env, region.base_url_env),
            base_url=region.base_url,
            auth_type="api_key",
            api_mode="chat_completions",
            hostnames=(region.base_url.split("/")[2],),
            models_dev_id=region.models_dev_id,
            fallback_models=region.fallback_models,
            picker_group=_PICKER_GROUP,
            picker_after=region.picker_after,
        )
    )

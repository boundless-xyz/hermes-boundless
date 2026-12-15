"""Boundless model-provider plugin for Hermes Agent.

Picking Boundless in `hermes model` lists the models your key can use, live, with their context windows; models we
add or retire show up with no config change. The key is read from BOUNDLESS_API_KEY (shell or ~/.hermes/.env).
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
_cache: dict = {"at": 0.0, "rows": None}


def _catalog_rows(timeout: float = 5.0):
    """The public catalog, kept for an hour so context lookups on every turn cost no request."""
    now = time.monotonic()
    if _cache["rows"] is None or now - _cache["at"] > _CACHE_SECONDS:
        rows = bl.fetch_catalog(os.environ.get("BOUNDLESS_CONSOLE") or bl.DEFAULT_CONSOLE, timeout)
        if rows is None:
            return _cache["rows"]  # keep the last good copy on an outage
        _cache.update(at=now, rows=rows)
    return _cache["rows"]


class BoundlessProfile(ProviderProfile):
    def fetch_models(self, *, api_key=None, base_url=None, timeout=8.0):
        listed = bl.fetch_listed(api_key, base_url or self.base_url, timeout)
        return bl.build_ids(_catalog_rows(timeout=timeout), listed)  # None: Hermes uses fallback_models

    def live_context_length(self, model, *, api_key="", base_url=""):
        return bl.context_length(_catalog_rows(), model)

    def get_model_context_length(self, model):
        return bl.context_length(_cache["rows"], model)


register_provider(
    BoundlessProfile(
        name=bl.PROVIDER_ID,
        aliases=("boundless-ai", "boundless-inference"),
        display_name="Boundless",
        description="Boundless inference: open and frontier models, live model list",
        signup_url="https://inference.boundless.network",
        env_vars=(bl.KEY_ENV, bl.BASE_URL_ENV),
        base_url=bl.DEFAULT_BASE_URL,
        auth_type="api_key",
        api_mode="chat_completions",
        hostnames=("api.inference.boundless.network",),
        models_dev_id="boundless",
        fallback_models=("qwen/qwen4-35b-a3b", "deepseek/deepseek-v4.1-flash-1214", "z-ai/glm-5.3"),
    )
)

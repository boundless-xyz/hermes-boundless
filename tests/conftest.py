"""Minimal stand-ins for Hermes's `providers` package, so the tests run without Hermes installed."""

import pathlib
import sys
import types
from dataclasses import dataclass, field

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

REGISTRY: dict = {}


@dataclass
class ProviderProfile:
    name: str
    aliases: tuple = ()
    display_name: str = ""
    description: str = ""
    signup_url: str = ""
    env_vars: tuple = ()
    base_url: str = ""
    auth_type: str = "api_key"
    api_mode: str = "chat_completions"
    hostnames: tuple = ()
    models_dev_id: str = ""
    fallback_models: tuple = ()
    default_headers: dict = field(default_factory=dict)
    picker_group: tuple = ()
    picker_after: str = ""


providers = types.ModuleType("providers")
providers.register_provider = lambda profile: REGISTRY.__setitem__(profile.name, profile)
providers.REGISTRY = REGISTRY
base = types.ModuleType("providers.base")
base.ProviderProfile = ProviderProfile
providers.base = base
sys.modules.setdefault("providers", providers)
sys.modules.setdefault("providers.base", base)

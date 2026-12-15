import catalog as bl
import providers

qwen = {"id": "qwen3.6", "contextTokens": 262144, "serving": True}
dsv4 = {"id": "dsv4", "contextTokens": 16000, "serving": True}
retiring = {**dsv4, "id": "old", "retiresAt": "2026-12-31"}
hidden = {**dsv4, "id": "hidden", "serving": False}


def test_key_list_decides_and_matches_alias_and_legacy_ids():
    renamed = {**dsv4, "id": "boundless/deepseek-v4.1-flash-1017-abliterated"}
    ids = bl.build_ids([qwen, dsv4, renamed], ["boundless/qwen3.6", "deepseek-v4.1-flash-abliterated"])
    assert ids == ["boundless/qwen3.6", "deepseek-v4.1-flash-abliterated"]


def test_retiring_dropped_hidden_model_the_key_lists_kept():
    assert bl.build_ids([qwen, retiring, hidden], None) == ["qwen3.6"]
    assert bl.build_ids([qwen, retiring, hidden], ["hidden", "old"]) == ["hidden"]


def test_no_catalog_uses_key_ids_and_nothing_at_all_is_none():
    assert bl.build_ids(None, ["mystery"]) == ["mystery"]
    assert bl.build_ids(None, None) is None


def test_context_length_matches_alias_and_unknown_is_none():
    assert bl.context_length([qwen], "boundless/qwen3.6") == 262144
    assert bl.context_length([qwen], "nope") is None
    assert bl.context_length(None, "qwen3.6") is None


def test_fetches_send_the_key_only_to_models_and_degrade_to_none():
    seen = []

    def fetch(url, headers, timeout):
        seen.append((url, headers.get("Authorization")))
        if url.endswith("/api/catalog"):
            return {"data": [qwen]}
        raise OSError("down")

    assert bl.fetch_catalog("https://c.example/", fetch=fetch) == [qwen]
    assert bl.fetch_listed("sk-x", "https://a.example/v1/", fetch=fetch) is None
    assert bl.fetch_listed(None, fetch=fetch) is None
    assert seen == [("https://c.example/api/catalog", None), ("https://a.example/v1/models", "Bearer sk-x")]


def test_profile_registers_with_boundless_endpoint_and_key_env():
    import pathlib
    import runpy

    runpy.run_path(str(pathlib.Path(bl.__file__).with_name("__init__.py")), run_name="boundless_plugin")
    profile = providers.REGISTRY["boundless"]
    assert profile.base_url == "https://api.inference.boundless.network/v1"
    assert profile.env_vars[0] == "BOUNDLESS_API_KEY"
    assert profile.api_mode == "chat_completions"


def test_eu_region_registers_its_own_endpoint_key_and_catalog(monkeypatch):
    import pathlib
    import runpy

    runpy.run_path(str(pathlib.Path(bl.__file__).with_name("__init__.py")), run_name="boundless_plugin")
    us, eu = providers.REGISTRY["boundless"], providers.REGISTRY["boundless-eu"]
    assert eu.base_url == "https://api.eu.inference.boundless.network/v1"
    assert eu.env_vars[0] == "BOUNDLESS_EU_API_KEY"
    assert eu.picker_group == us.picker_group and eu.picker_after == "boundless"
    seen = []
    monkeypatch.setattr(bl, "fetch_catalog", lambda url, timeout=5.0: seen.append(url) or [{"id": "m", "contextTokens": 7}])
    assert eu.live_context_length("m") == 7 and us.live_context_length("m") == 7
    assert seen == ["https://eu.inference.boundless.network", "https://inference.boundless.network"]

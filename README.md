# Boundless provider plugin for Hermes Agent

Model-provider plugin for [Hermes Agent](https://hermes-agent.nousresearch.com) and Hermes Desktop. Choose **Boundless** in `hermes model` and Hermes lists the
models your key can use, live, with their context windows. Models we add or retire show up on Hermes's next catalog refresh, with no config change.
Standard library only; no extra dependencies.

```bash
# the plugin directory is the install unit: copy it to the Hermes home (or your profile's home)
mkdir -p ~/.hermes/plugins/model-providers && cp -r hermes-plugin ~/.hermes/plugins/model-providers/boundless
echo 'BOUNDLESS_API_KEY=YOUR_API_KEY' >> ~/.hermes/.env
hermes model   # pick Boundless
```

Create a key in the [console](https://inference.boundless.network). Provider id `boundless` (aliases `boundless-ai`, `boundless-inference`), base URL
`https://api.inference.boundless.network/v1` (override with `BOUNDLESS_BASE_URL`), OpenAI chat completions format.

## How the list is built

- With a key: the public `/api/catalog` filtered by the models the key lists at `/v1/models`. The key decides; retiring models stay out.
- Without a key, or with one the gateway rejects: the public catalog's serving models.
- Both unreachable: Hermes uses a short built-in fallback list.
- Context windows come from the same catalog (cached an hour). `BOUNDLESS_CONSOLE` overrides the catalog host.

The plugin reads no credential files, runs no commands and sends your key only to the gateway's `/v1/models` and inference endpoints. Prices are not shown by
Hermes's picker; they are on the [pricing page](https://inference.boundless.network).

Without the plugin, `npx @boundless.md/setup` writes a custom provider into `~/.hermes/config.yaml`, which keeps working.

Test: `cd hermes-plugin && python -m pytest` (needs `pytest`; Hermes is stubbed).

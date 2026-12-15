# Boundless provider plugin for Hermes Agent

Model-provider plugin for [Hermes Agent](https://hermes-agent.nousresearch.com) and Hermes Desktop. Choose **Boundless** in
`hermes model` and Hermes lists the models your key can use, live, with their context windows. Models Boundless adds or
retires show up on Hermes's next catalog refresh, with no config change. Standard library only; no extra dependencies.

## Install

```bash
hermes plugins install boundless-xyz/hermes-boundless --enable
hermes model   # pick Boundless (US) or Boundless (EU)
```

Boundless has two regions, and a key belongs to one of them. Hermes shows both in the provider picker; pick the one
your key comes from, or set its key yourself:

| Region | Provider id | Base URL | Key | Console (create the key here) |
| --- | --- | --- | --- | --- |
| US | `boundless` | `https://api.inference.boundless.network/v1` | `BOUNDLESS_API_KEY` | [inference.boundless.network](https://inference.boundless.network) |
| EU | `boundless-eu` | `https://api.eu.inference.boundless.network/v1` | `BOUNDLESS_EU_API_KEY` | [eu.inference.boundless.network](https://eu.inference.boundless.network) |

```bash
echo 'BOUNDLESS_API_KEY=YOUR_API_KEY' >> ~/.hermes/.env        # US
echo 'BOUNDLESS_EU_API_KEY=YOUR_API_KEY' >> ~/.hermes/.env     # EU
```

Both use the OpenAI chat completions format. One-off use: `hermes chat --provider boundless-eu -m <model id>`.
Overrides: `BOUNDLESS_BASE_URL` / `BOUNDLESS_EU_BASE_URL` for the gateway, `BOUNDLESS_CONSOLE` /
`BOUNDLESS_EU_CONSOLE` for the catalog host. Aliases: `boundless-us`, `boundless-ai`, `boundless-inference` (US),
`boundless-europe` (EU).

## How the model list is built

- With a key: the public `/api/catalog` filtered by the models the key lists at `/v1/models`. The key decides; retiring
  models stay out.
- Without a key, or with one the gateway rejects: the public catalog's serving models.
- Both unreachable: Hermes uses a short built-in fallback list.
- Each region reads its own catalog; context windows come from it too, cached for an hour.

## What it does on your machine

The plugin reads no files, runs no commands and makes two kinds of network call: `GET /api/catalog` on the
region's console (public, no key) and `GET /v1/models` on the gateway with your key. Inference requests are
made by Hermes itself. Hermes's model picker has no price field; prices are on the
[models page](https://inference.boundless.network/models).

## Develop

- Unit tests: `python -m pytest` (needs `pytest`; Hermes is stubbed).
- End to end, in a container (Hermes is never installed on your machine):

  ```bash
  docker build -t hermes-boundless-e2e e2e
  docker run --rm -v "$PWD":/plugin:ro hermes-boundless-e2e                         # no key: checks 1-3
  docker run --rm -v "$PWD":/plugin:ro --env-file key.env hermes-boundless-e2e      # key.env: BOUNDLESS_API_KEY=... and/or BOUNDLESS_EU_API_KEY=...
  ```

  It runs `hermes plugins validate` (the catalog admission gate), installs the plugin from git, checks the provider and
  the live model list, and with a key runs a real chat with a terminal tool call.

## CI

- `test`: unit tests on every PR and push. No secrets.
- `e2e`: the container e2e with a real key. The key is a secret of two environments, never of the repository, so PR
  runs and forks cannot read it. It runs by itself on pushes to `main`. On a PR it runs only when a maintainer adds the
  `run-e2e` label and then approves the `e2e` environment run. The PR's code receives the key, so read the diff before
  labelling. The label is removed after each run, so every new commit needs a new label and approval.
- PR runs from external contributors wait for a maintainer's approval before any workflow starts.

## License

MIT

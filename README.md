# Boundless provider plugin for Hermes Agent

Model-provider plugin for [Hermes Agent](https://hermes-agent.nousresearch.com) and Hermes Desktop. Choose **Boundless** in
`hermes model` and Hermes lists the models your key can use, live, with their context windows. Models Boundless adds or
retires show up on Hermes's next catalog refresh, with no config change. Standard library only; no extra dependencies.

## Install

```bash
hermes plugins install boundless-xyz/hermes-boundless --enable
echo 'BOUNDLESS_API_KEY=YOUR_API_KEY' >> ~/.hermes/.env
hermes model   # pick Boundless
```

Create a key in the [Boundless console](https://inference.boundless.network). Provider id `boundless` (aliases
`boundless-ai`, `boundless-inference`), base URL `https://api.inference.boundless.network/v1` (override with
`BOUNDLESS_BASE_URL`), OpenAI chat completions format. One-off use: `hermes chat --provider boundless -m <model id>`.

## How the model list is built

- With a key: the public `/api/catalog` filtered by the models the key lists at `/v1/models`. The key decides; retiring
  models stay out.
- Without a key, or with one the gateway rejects: the public catalog's serving models.
- Both unreachable: Hermes uses a short built-in fallback list.
- Context windows come from the same catalog, cached for an hour. `BOUNDLESS_CONSOLE` overrides the catalog host.

## What it does on your machine

The plugin reads no files, runs no commands and makes two kinds of network call: `GET /api/catalog` on
inference.boundless.network (public, no key) and `GET /v1/models` on the gateway with your key. Inference requests are
made by Hermes itself. Hermes's model picker has no price field; prices are on the
[models page](https://inference.boundless.network/models).

## Develop

- Unit tests: `python -m pytest` (needs `pytest`; Hermes is stubbed).
- End to end, in a container (Hermes is never installed on your machine):

  ```bash
  docker build -t hermes-boundless-e2e e2e
  docker run --rm -v "$PWD":/plugin:ro hermes-boundless-e2e                         # no key: checks 1-3
  docker run --rm -v "$PWD":/plugin:ro --env-file key.env hermes-boundless-e2e      # key.env: BOUNDLESS_API_KEY=...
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

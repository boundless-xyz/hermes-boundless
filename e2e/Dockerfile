# Hermes Agent in a throwaway container, to test this plugin the way a user installs it.
# The API key is never an ARG or ENV here: it only arrives at `docker run --env-file`.
FROM python:3.12-slim-bookworm
ARG HERMES_REF=main
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates build-essential \
 && rm -rf /var/lib/apt/lists/*
ENV HERMES_HOME=/opt/hermes-home HERMES_RUNTIME_DIR=/opt/hermes-home/tools
RUN curl -fsSL "https://raw.githubusercontent.com/NousResearch/hermes-agent/$HERMES_REF/scripts/install.sh" -o /tmp/install.sh \
 && bash /tmp/install.sh --branch "$HERMES_REF" --dir /opt/hermes --hermes-home "$HERMES_HOME" \
      --non-interactive --skip-browser --skip-computer-use \
 && for c in /opt/hermes/.hermes/bin/hermes /opt/hermes/venv/bin/hermes /opt/hermes-home/bin/hermes /root/.local/bin/hermes; do \
      [ -x "$c" ] && ln -sf "$c" /usr/local/bin/hermes && break; done \
 && hermes pm repair && hermes --version
COPY test.sh /e2e/test.sh
# Hermes refuses to start its gateway as root in a container (it would leave root-owned files in HERMES_HOME).
# This container is thrown away after one run, so allow it; a chown -R of the install would double the image size.
ENV HERMES_ALLOW_ROOT_GATEWAY=1
ENTRYPOINT ["/e2e/test.sh"]

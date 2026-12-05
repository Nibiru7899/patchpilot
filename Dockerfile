# syntax=docker/dockerfile:1.7
#
# PatchPilot container image.
#
# SECURITY / ISOLATION
# --------------------
# PatchPilot *executes the test suite of the repository it repairs*, and it executes
# LLM-generated code changes against it. Treat both as untrusted. PatchPilot's own temp-dir
# sandbox isolates candidate patches from each other and from your working tree, but it is NOT
# a security boundary. Running inside this container is the recommended isolation:
#
#   # Tests / offline commands: no network at all.
#   docker run --rm --network=none -v "$PWD:/work" patchpilot <subcommand> [args]
#
#   # Repair runs: network is needed ONLY for the outbound HTTPS calls to the LLM API
#   # (DEEPSEEK_BASE_URL). Pass the key via env/--env-file; never bake it into the image.
#   docker run --rm --env-file .env -v "$PWD:/work" patchpilot <subcommand> [args]
#
# Tips:
#   * Add `--user "$(id -u):$(id -g)"` so diffs/reports written into /work are owned by you.
#   * Add `--read-only --tmpfs /tmp` and resource limits (`--memory`, `--cpus`, `--pids-limit`)
#     for extra hardening; sandboxes are created under $TMPDIR (/tmp).
#   * The target repo's own dependencies must be importable in the container. Extend this image
#     (FROM patchpilot) or pass extra packages at build time: --build-arg EXTRA_PIP="numpy requests".

ARG PYTHON_IMAGE=python:3.12-slim

# ---------------------------------------------------------------------------- builder
FROM ${PYTHON_IMAGE} AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /src
RUN pip install --upgrade pip build

COPY pyproject.toml LICENSE ./
COPY patchpilot ./patchpilot
RUN python -m build --wheel --outdir /dist

# ---------------------------------------------------------------------------- runtime
FROM ${PYTHON_IMAGE} AS runtime

# Extra packages installed into the runtime image (pytest is needed to run most target suites).
ARG EXTRA_PIP="pytest>=8"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY --from=builder /dist/*.whl /tmp/dist/
RUN pip install /tmp/dist/*.whl ${EXTRA_PIP} \
    && rm -rf /tmp/dist

# Unprivileged user; the repository under repair is bind-mounted at /work.
RUN groupadd --system --gid 10001 patchpilot \
    && useradd --system --uid 10001 --gid patchpilot --create-home --home-dir /home/patchpilot \
       --shell /usr/sbin/nologin patchpilot \
    && mkdir -p /work \
    && chown patchpilot:patchpilot /work

USER patchpilot
WORKDIR /work

LABEL org.opencontainers.image.title="patchpilot" \
      org.opencontainers.image.description="Autonomous, test-verified program repair powered by LLMs" \
      org.opencontainers.image.licenses="MIT"

ENTRYPOINT ["patchpilot"]
CMD ["--help"]

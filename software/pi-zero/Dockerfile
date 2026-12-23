FROM python:3.11-slim-bookworm AS builder

ARG UV_VERSION=0.12.0
ARG TARGETARCH
ARG TARGETVARIANT

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    case "${TARGETARCH}/${TARGETVARIANT}" in \
        amd64/*) uv_arch="x86_64-unknown-linux-gnu" ;; \
        arm64/*) uv_arch="aarch64-unknown-linux-gnu" ;; \
        arm/v7) uv_arch="armv7-unknown-linux-gnueabihf" ;; \
        *) echo "Unsupported build architecture: ${TARGETARCH}/${TARGETVARIANT}" >&2; exit 1 ;; \
    esac; \
    curl --fail --location --silent --show-error \
        "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-${uv_arch}.tar.gz" \
        --output /tmp/uv.tar.gz; \
    tar -xzf /tmp/uv.tar.gz -C /tmp; \
    install "/tmp/uv-${uv_arch}/uv" /usr/local/bin/uv; \
    install "/tmp/uv-${uv_arch}/uvx" /usr/local/bin/uvx; \
    rm -rf /tmp/uv.tar.gz "/tmp/uv-${uv_arch}"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ ./src/
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.11-slim-bookworm AS runtime

ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libsdl2-2.0-0 libudev1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv

ENTRYPOINT ["wii-mini-controller-bridge"]
CMD ["--rate-hz", "250"]

FROM ubuntu:24.04

ARG LEAN_VERSION=4.36.0
ARG LEAN_SHA256=2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb

WORKDIR /workspace
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git zstd tar && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL "https://github.com/leanprover/lean4/releases/download/v4.36.0/lean-4.36.0-linux.tar.zst" -o /tmp/lean.tar.zst \
    && echo "$LEAN_SHA256  /tmp/lean.tar.zst" | sha256sum -c - \
    && tar --no-same-owner --zstd -xf /tmp/lean.tar.zst -C /opt \
    && rm /tmp/lean.tar.zst \
    && ln -s /opt/lean-4.36.0-linux/bin/lean /usr/local/bin/lean \
    && ln -s /opt/lean-4.36.0-linux/bin/lake /usr/local/bin/lake
COPY lakefile.toml lake-manifest.json lean-toolchain LaapFormal.lean ./
RUN lean --version
RUN git config --system --add safe.directory /workspace/.lake/packages/mathlib
RUN lake update mathlib
RUN lake exe cache get
RUN lake env lean LaapFormal.lean

USER 1000:1000

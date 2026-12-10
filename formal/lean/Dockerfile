FROM leanprover/lean4:latest

WORKDIR /workspace
COPY lakefile.toml lake-manifest.json ./
RUN lake update && lake env lean --version && lake env lean LaapFormal.lean
COPY LaapFormal.lean ./
RUN lake env lean LaapFormal.lean
USER 1000:1000
ENTRYPOINT ["lake","env","lean"]

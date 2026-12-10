FROM leanprover/lean4:v4.36.0

WORKDIR /workspace
COPY lakefile.toml lake-manifest.json LaapFormal.lean ./
RUN lake update
RUN lake env lean --version
RUN lake env lean LaapFormal.lean

USER 1000:1000
ENTRYPOINT ["lake","env","lean"]

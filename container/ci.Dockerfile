# The CI image of .github/workflows/regression.yml (#459): the base image and
# openfoam2606-dev version pinned in pgf-toolchain.def, plus the tools the jobs
# need. The workflow's image job builds it only when its inputs change, pushes it
# to ghcr.io and every job runs in it, so ESI's apt mirror and Docker Hub are
# needed only for a rebuild.
ARG BASE
FROM ${BASE}
ARG FOAM_DEV_VERSION
RUN set -eu; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get -o Acquire::Retries=3 update -q; \
    apt-get -o Acquire::Retries=3 install -y --no-install-recommends --allow-downgrades \
        python3 git ca-certificates zstd procps hwloc-nox "openfoam2606-dev=$FOAM_DEV_VERSION"; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/*

# The CI image of .github/workflows/regression.yml (#459): the base image and
# openfoam2606-dev version pinned in pgf-toolchain.def, plus the tools the jobs
# need, uv at the version pinned in utilities/pgf/pack.sh. The workflow's image job builds it only when its inputs change, pushes it
# to ghcr.io and every job runs in it, so ESI's apt mirror and Docker Hub are
# needed only for a rebuild.
ARG BASE
FROM ${BASE}
ARG FOAM_DEV_VERSION
ARG UV_VERSION
ARG UV_SHA256
RUN set -eu; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get -o Acquire::Retries=3 update -q; \
    apt-get -o Acquire::Retries=3 install -y --no-install-recommends --allow-downgrades \
        python3 git curl ca-certificates zstd procps hwloc-nox "openfoam2606-dev=$FOAM_DEV_VERSION"; \
    curl -fsSL -o /tmp/uv.tar.gz "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-x86_64-unknown-linux-gnu.tar.gz"; \
    echo "$UV_SHA256  /tmp/uv.tar.gz" | sha256sum -c -; \
    tar -xzf /tmp/uv.tar.gz -C /usr/local/bin --strip-components=1 uv-x86_64-unknown-linux-gnu/uv; \
    rm /tmp/uv.tar.gz; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/*

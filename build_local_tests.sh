#! /bin/bash
set -euo pipefail

# Nexus creds for the private `uvtools` index. Dockerfile.test consumes them as
# the two BuildKit secrets CI passes; locally they are read out of ~/.netrc so
# nothing has to be exported by hand (needs VPN).
NETRC_FILE=${NETRC_FILE:-$HOME/.netrc}
: "${UV_INDEX_INTERNAL_PYPI_USERNAME:=$(awk '$1=="machine" && $2=="nexus.3dcra.net" {print $4}' "$NETRC_FILE")}"
: "${UV_INDEX_INTERNAL_PYPI_PASSWORD:=$(awk '$1=="machine" && $2=="nexus.3dcra.net" {print $6}' "$NETRC_FILE")}"
export UV_INDEX_INTERNAL_PYPI_USERNAME UV_INDEX_INTERNAL_PYPI_PASSWORD

docker build \
  --platform linux/amd64 \
  --network=host \
  --file Dockerfile.test \
  --target tests \
  --secret id=UV_INDEX_INTERNAL_PYPI_USERNAME,env=UV_INDEX_INTERNAL_PYPI_USERNAME \
  --secret id=UV_INDEX_INTERNAL_PYPI_PASSWORD,env=UV_INDEX_INTERNAL_PYPI_PASSWORD \
  -t slicer-engine-test \
  .

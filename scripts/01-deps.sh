#!/bin/bash
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  build-essential bc bison flex libssl-dev libncurses-dev libelf-dev \
  git curl wget zip unzip xz-utils cpio kmod rsync ccache python3 python-is-python3 \
  ca-certificates binutils-aarch64-linux-gnu
echo "=== versoes ==="
gcc --version | head -1
make --version | head -1
python3 --version
echo "DEPS-OK"

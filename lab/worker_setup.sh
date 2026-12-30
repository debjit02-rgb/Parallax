set -euo pipefail
umask 077
mkdir -p "$HOME/.parallax-hackmas"
cd "$HOME/.parallax-hackmas"
exec 9>bootstrap.lock
flock -w 40 9
if [ ! -f wasi.ready ]; then
  test -x env/bin/python3 || python3 -m venv env
  env/bin/python3 -m pip install --disable-pip-version-check --quiet --no-cache-dir --only-binary=:all: --require-hashes -r /dev/stdin <<'REQ'
wasmtime==51.0.0 --hash=sha256:cb4a48bae3de3c0ca99a67e05debbe4bfe48bea7f25ac71ee42fb3fd681ef93c
REQ
  curl -fsSL --max-time 25 https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.3/python-3.15.3-wasi_sdk-33.zip -o python.zip
  echo '5c16423350e8ea3fc91d197ba17a3bff79e3ff17e4378c8e47f8f69be277ae09  python.zip' | sha256sum -c - --status
  python3 -m zipfile -e python.zip runtime
  touch wasi.ready
fi
flock -u 9

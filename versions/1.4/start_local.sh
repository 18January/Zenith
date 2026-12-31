#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
. .venv/bin/activate
if ! python -c 'import llama_cpp; assert llama_cpp.__version__=="0.3.38"' 2>/dev/null; then
    python -m pip install numpy diskcache typing-extensions jinja2
    python -m pip install --only-binary=:all: --no-deps --index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38 || CMAKE_ARGS="-DGGML_METAL=OFF" python -m pip install llama-cpp-python==0.3.38
fi
python setup_local.py
exec python server.py

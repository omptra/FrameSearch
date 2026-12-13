#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p .venv/minilm
cd .venv/minilm
base=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main
curl -fsSL "$base/tokenizer.json" -o tokenizer.json.tmp
curl -fsSL "$base/onnx/model_quint8_avx2.onnx" -o model.onnx.tmp
sha256sum -c <<'HASHES'
b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21  model.onnx.tmp
be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037  tokenizer.json.tmp
HASHES
mv model.onnx.tmp model.onnx
mv tokenizer.json.tmp tokenizer.json

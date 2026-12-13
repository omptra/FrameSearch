#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p .venv/clip
cd .venv/clip
base=https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main
for file in tokenizer.json onnx/vision_model_quantized.onnx onnx/text_model_quantized.onnx; do
    curl -fsSL "$base/$file" -o "${file##*/}.tmp"
done
sha256sum -c <<'HASHES'
73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a  text_model_quantized.onnx.tmp
f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd  tokenizer.json.tmp
583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299  vision_model_quantized.onnx.tmp
HASHES
for file in tokenizer.json vision_model_quantized.onnx text_model_quantized.onnx; do
    mv "$file.tmp" "$file"
done

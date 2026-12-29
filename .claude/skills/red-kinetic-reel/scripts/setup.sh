#!/usr/bin/env bash
# Installs python deps and downloads models to ~/.cache/red-kinetic-reel (hosts: pypi.org, github.com).
set -e
M=${RKR_MODELS:-$HOME/.cache/red-kinetic-reel}; mkdir -p "$M"
python3 -c "import cv2,numpy,scipy,PIL,onnxruntime,onnx,sherpa_onnx" 2>/dev/null || \
  pip install -q numpy scipy pillow opencv-python-headless onnxruntime onnx sherpa-onnx
get(){ [ -s "$M/$1" ] || { curl -fsSL -o "$M/$1.part" "$2" && mv "$M/$1.part" "$M/$1"; }; }
get rvm.onnx https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx &
get isnet.onnx https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx &
get silero_vad.onnx https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx &
if [ ! -s "$M/small-decoder.int8.onnx" ]; then
  get whisper.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2
  tar -xjf "$M/whisper.tar.bz2" -C "$M" --strip-components=1 --wildcards '*int8.onnx' '*tokens.txt'
  rm "$M/whisper.tar.bz2"
fi
wait; ls "$M"; command -v ffmpeg >/dev/null || echo "MISSING ffmpeg"

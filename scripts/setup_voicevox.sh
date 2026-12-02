#!/usr/bin/env bash
# リールの読み上げ音声に使う VOICEVOX（音声合成）を用意する。
# 使う声は 冥鳴ひまり・春日部つむぎ・玄野武宏・青山龍星。音声を使うときは「VOICEVOX:〇〇」のクレジット表記が必要。
# 利用規約：https://github.com/VOICEVOX/voicevox_vvm/blob/main/TERMS.txt
set -euo pipefail

core="0.16.2"
ort="1.17.3"
dir="${VOICEVOX_DIR:-$HOME/.cache/voicevox}"
mkdir -p "$dir/models" "$dir/onnxruntime"

python -c "import voicevox_core" 2>/dev/null || pip install -q \
  "https://github.com/VOICEVOX/voicevox_core/releases/download/${core}/voicevox_core-${core}-cp310-abi3-manylinux_2_34_x86_64.whl"
python -c "import numpy, scipy" 2>/dev/null || pip install -q numpy scipy

if ! ls "$dir"/onnxruntime/lib/libvoicevox_onnxruntime.so* > /dev/null 2>&1; then
  curl -fsSL --retry 3 "https://github.com/VOICEVOX/onnxruntime-builder/releases/download/voicevox_onnxruntime-${ort}/voicevox_onnxruntime-linux-x64-${ort}.tgz" \
    | tar -xz -C "$dir/onnxruntime" --strip-components=1
fi

if [ ! -d "$dir/open_jtalk_dic_utf_8-1.11" ]; then
  curl -fsSL --retry 3 "https://github.com/r9y9/open_jtalk/releases/download/v1.11.1/open_jtalk_dic_utf_8-1.11.tar.gz" \
    | tar -xz -C "$dir"
fi

# 0.vvm＝春日部つむぎ（海外反応のナレーション）、1.vvm＝冥鳴ひまり（虚構図鑑）、4.vvm＝玄野武宏・15.vvm＝青山龍星（海外反応のセリフ）
for m in 0 1 4 15; do
  [ -s "$dir/models/$m.vvm" ] || curl -fsSL --retry 3 -o "$dir/models/$m.vvm" \
    "https://github.com/VOICEVOX/voicevox_vvm/releases/download/${core}/$m.vvm"
done

python -c "from autopost.story import tts; assert tts.available(); print('VOICEVOX の準備ができました')"

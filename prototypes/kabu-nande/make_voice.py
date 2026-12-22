"""「株のなんで？」のセリフを、言いかえ育児の試作と同じ仕組み（Gemini の読み上げ）で作る。

声は voice/cast.json で指定した、用意された声を使う。できている声は作り直さない（作り直すときは wav を消す）。
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("drama_voice", HERE.parent / "iikae-drama" / "make_voice.py")
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
voice.HERE, voice.OUT = HERE, HERE / "voice"
GOOD = 8  # この点以上なら、読み直さない（読み上げの回数の上限にかかりやすいため）


def make(item, ids, key):
    """1行を読ませて採点し、点が低いときだけ、もう一度読ませて良い方を残す。"""
    name, (who, text, style) = item
    best, log = None, []
    for _ in range(3):
        audio, err = voice.speak(ids[who], text, style, key)
        if not audio:
            log.append(f"{name} 失敗 {err}")
            continue
        score, note = voice.listen(audio, text, style, key)
        log.append(f"{name} {score} {json.dumps(note, ensure_ascii=False)}")
        score = 5 if score is None else score
        if best is None or score > best[0]:
            best = (score, audio)
            (voice.OUT / f"{name}.wav").write_bytes(audio)
        if score >= GOOD:
            break
    return log


voice.make = make

if __name__ == "__main__":
    sys.exit(voice.main())

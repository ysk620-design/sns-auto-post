"""「スナックかぶ子」のセリフを、言いかえ育児の試作と同じ仕組み（Gemini の読み上げ）で作る。

声は voice/cast.json で指定した、用意された声を使う。できている声は作り直さない（作り直すときは wav を消す）。
"""
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("drama_voice", HERE.parent / "iikae-drama" / "make_voice.py")
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
voice.HERE, voice.OUT = HERE, HERE / "voice"
GOOD = 4  # この点より上なら、読み直さない（読み上げは1日100回まで。言葉のまちがいは4点以下になる）


def speak(who, text, style, key):
    """1回読ませる。上限（429）のときは Google が返した待ち時間に従う。1日の上限なら、待っても無駄なので全部やめる。"""
    for _ in range(6):
        code, res = voice.g._post(f"{voice.g.API}/models/{voice.TTS}:generateContent", {
            "contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": who}}}}, key)
        if code not in (429, 503):
            break
        detail = json.dumps(res.get("error", {}).get("details", []))
        print("上限", re.findall(r'"(quotaId|quotaValue|retryDelay)": "([^"]+)"', detail), flush=True)
        if "PerDay" in detail:
            raise SystemExit("今日の読み上げの上限に達した。日が変わったら、もう一度走らせる")
        delay = re.search(r'"retryDelay": "(\d+)', detail)
        time.sleep(int(delay.group(1)) + 3 if delay else 40)
    return (voice.find_audio(res) if code == 200 else None), f"{code} {voice.g._error_text(res)[:90]}"


def make(item, ids, key):
    """1行を読ませて採点し、点が低いときだけ、もう一度読ませて良い方を残す。"""
    name, (who, text, style) = item
    best, log = None, []
    for _ in range(2):
        audio, err = speak(ids[who], text, style, key)
        if not audio:
            log.append(f"{name} 失敗 {err}")
            continue
        score, note = voice.listen(audio, text, style, key)
        log.append(f"{name} {score} {json.dumps(note, ensure_ascii=False)}")
        score = 5 if score is None else score
        if best is None or score > best[0]:
            best = (score, audio)
            (voice.OUT / f"{name}.wav").write_bytes(audio)
        if score > GOOD:
            break
    return log



def main():
    key = voice.g.api_key()
    if not key:
        return 0
    lines = json.loads((HERE / "voices.json").read_text(encoding="utf-8"))["lines"]
    ids = json.loads((voice.OUT / "cast.json").read_text())
    for item in lines.items():  # 上限にかかりやすいので、1つずつ順番に
        if not (voice.OUT / f"{item[0]}.wav").exists():
            print("\n".join(make(item, ids, key)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""試作のセリフを Gemini の読み上げで作り、voice/<番号>.wav に保存する（GEMINI_API_KEY が必要）。

声は文章で指定して1回だけ作り、番号を voice/cast.json に残して使い回す（作れないときは用意された声を使う）。
Gemini に聞かせて「言葉が合っているか・自然か」を採点し、低いときだけもう1回読ませて良い方を選ぶ。
"""
import base64
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen as g  # noqa: E402

OUT = HERE / "voice"
TTS, EAR = "gemini-3.8-flash-tts", "gemini-flash-latest"
SPARE = "gemini-3.8-flash-lite-tts"  # TTS の回数の上限に当たったときに使う


def find_audio(o):
    if isinstance(o, dict):
        if isinstance(o.get("data"), str) and len(o["data"]) > 1000:
            return base64.b64decode(o["data"])
        o = list(o.values())
    for v in o if isinstance(o, list) else []:
        if (a := find_audio(v)):
            return a
    return None


def cast(spec, key):
    path = OUT / "cast.json"
    ids = json.loads(path.read_text()) if path.exists() else {}
    for who, c in spec.items():
        if who in ids:
            continue
        if "input" not in c:  # 用意された声をそのまま使う
            ids[who] = c["fallback"]
            continue
        code, res = g._post(f"{g.API}/voices", {"store": True, "voice": {
            "model": TTS, "type": "prompted", "display_name": c["display_name"], "gender": c["gender"],
            "language_code": "ja-JP", "prompted": {"input": c["input"]}}}, key)
        vid = res.get("id") or (res.get("voice") or {}).get("id") or str(res.get("name", "")).split("/")[-1]
        print("声", who, code, "できた" if code == 200 and vid else g._error_text(res))
        ids[who] = vid if code == 200 and vid else c["fallback"]
    path.write_text(json.dumps(ids, indent=1))
    return ids


def listen(wav, text, style, key):
    """聞かせて採点する（0〜10）。聞けなかったときは None。"""
    ask = (f"Listen to this Japanese line from a short family drama. Intended words: 「{text}」. Intended delivery: {style}. "
           'Return JSON only: {"heard": "what you hear in Japanese", "words_ok": true/false, '
           '"natural": 0-10 (10 = sounds like a real human actor, 0 = robotic), "problem": "short"}')
    code, res = g._post(f"{g.API}/models/{EAR}:generateContent", {
        "contents": [{"role": "user", "parts": [{"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav).decode()}},
                                                {"text": ask}]}],
        "generationConfig": {"responseMimeType": "application/json"}}, key)
    try:
        r = json.loads(res["candidates"][0]["content"]["parts"][-1]["text"])
        return r["natural"] - (0 if r["words_ok"] else 5), r
    except Exception:
        return None, g._error_text(res) if code != 200 else "読めない返事"


def speak(voice, text, style, key):
    """1回読ませる。1分あたりの回数の上限（429）や混雑（503）のときは、間をあけてやり直す。"""
    for model, wait in ((TTS, 0), (TTS, 25), (SPARE, 0), (SPARE, 30)):
        time.sleep(wait)
        code, res = g._post(f"{g.API}/models/{model}:generateContent", {
            "contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}, key)
        if code not in (429, 503):
            break
    return (find_audio(res) if code == 200 else None), f"{code} {re.findall(r"PerDay|PerMinute", json.dumps(res))[:2]} {g._error_text(res)[:90]}"


def make(item, ids, key):
    name, (who, text, style) = item
    takes, log = [], []
    for _ in range(2):
        a, err = speak(ids[who], text, style, key)
        if not a:
            log.append(f"{name} 失敗 {err}")
            continue
        score, note = listen(a, text, style, key)
        log.append(f"{name} {score} {json.dumps(note, ensure_ascii=False)}")
        takes.append((score if score is not None else 5, a))
        if takes[-1][0] >= 8:
            break  # 十分に自然なら、2回目は読ませない（1日・1分あたりの回数に上限があるため）
    if takes:
        (OUT / f"{name}.wav").write_bytes(max(takes, key=lambda x: x[0])[1])
    return log


def main():
    key = g.api_key()
    if not key:
        return 0
    OUT.mkdir(exist_ok=True)
    spec = json.loads((HERE / "voices.json").read_text(encoding="utf-8"))
    ids = cast(spec["cast"], key)
    todo = [x for x in spec["lines"].items() if not (OUT / f"{x[0]}.wav").exists()]
    with ThreadPoolExecutor(1) as ex:
        for log in ex.map(lambda x: make(x, ids, key), todo):
            print("\n".join(log), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

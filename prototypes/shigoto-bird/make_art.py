"""シゴトの差：白い鳥のアイコンの仕上げと、えんじ色の投稿の見本（投稿には使わない）。"""
import asyncio
import base64
import copy
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from autopost import config, gridcover, render, imagegen as g  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
REF = base64.b64encode((HERE / "ref.jpg").read_bytes()).decode()
BASE = ("Edit this photo. Keep the same real white cockatoo, white shirt collar, black necktie and candid direct-flash snapshot look. "
        "Move the camera closer so the head, collar and necktie knot fill the frame, with a little burgundy space around the head. "
        "Make the plain wall a slightly brighter, richer burgundy red. {x} Realistic photograph, square, no text, no writing on the paper.")
JOBS = {
    "memo-a": BASE.format(x="The bird holds one small folded pale yellow paper note in its beak, clearly visible and large enough to read as a note, facing the camera."),
    "memo-b": BASE.format(x="The bird looks straight at the camera, holding one square pale yellow memo sheet firmly in its beak, the sheet hanging down to one side of the necktie without covering it."),
}


def one(name):
    out = OUT / f"{name}.jpg"
    if out.exists():
        return
    for model in ("gemini-nano-banana-2.1", "gemini-3.1-flash-image"):
        status, res = g._post(f"{g.API}/models/{model}:generateContent", {
            "contents": [{"parts": [{"inlineData": {"mimeType": "image/jpeg", "data": REF}}, {"text": JOBS[name]}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1", "imageSize": "1K"}},
        }, g.api_key())
        img = g._find_image(res) if status == 200 else None
        print(name, model, status, "ok" if img else g._error_text(res))
        if img:
            out.write_bytes(img)
            return


COVERS = [("エレベーターで", "社長と<br>2人きり"), ("会議で急に", "「どう<br>思う？」"), ("上司は内心イラッ", "「なんでも<br>いいです」"),
          ("忘れてた…", "「あの件<br>どうなった？」"), ("仕事始めに", "「今年の<br>目標は？」"), ("角が立たない", "「でも」の<br>言いかえ")]


def samples():
    src = next((ROOT / "queue/shigoto_no_sa").glob("2027-01-04-elevator*"))
    data = json.loads((src / "post.json").read_text(encoding="utf-8"))
    cfg = copy.deepcopy(config.load_accounts()["shigoto_no_sa"])
    cfg["grid_cover"] = True
    cfg["theme"] = {"main": "#4a1024", "base": "#fff4ec", "accent": "#c21f45", "accent_soft": "#e9b9a6",
                    "muted": "#a58a8f", "ink": "#4a1024", "hot": "#c21f45"}
    dark = {**cfg, "theme": {**cfg["theme"], "base": "#4a1024", "ink": "#ffffff", "hot": "#ffc9a8"}}
    gridcover.CSS = gridcover.CSS.replace("background:#fff;", "background:transparent;")
    items = []
    for i, (k, m) in enumerate(COVERS, 1):
        f = OUT / f"post{i}"
        f.mkdir(exist_ok=True)
        items.append((f, {**data, "grid_cover": {"kicker": k, "main": m, "num": "8"}}, dark))
    f = OUT / "table"
    f.mkdir(exist_ok=True)
    items.append((f, {**data, "grid_cover": False}, cfg))
    print(asyncio.run(render.render_posts(items)))


with ThreadPoolExecutor(2) as ex:
    list(ex.map(one, JOBS))
samples()

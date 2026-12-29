"""場面の表（layout "bamen"。縦長 1080×1920。言いかえ育児で使う。type "reel_only" で使う）。

1つの場面だけを、✕の返し1つと◯の返し3つで見せる。文は「子どものセリフ → 親の返し」。項目:
  title  2行（<br> で区切る。1行13文字くらいまで）。赤くする言葉を1つだけ <span class="hl">…</span> で囲む
  place  場所（英語。4コマとも同じ場所になる）
  ng     {kid, say, why, art}  つい言う返し。why は「そのあとどうなるか」（→ は自動で付く）
  ok     3つ。{kid, say, why, art}  伝わる返し。why は「なぜ伝わるか」
           kid 子どものセリフ（12文字まで） ／ say 親の返し（1行11文字まで。<br> で2行まで。✕は1行9文字まで）
           why ひとこと（17文字まで。✕は14文字まで） ／ art 絵の説明（英語。PARENT と CHILD で書く）
         「」と「子」は自動で付くので書かない
  ask    いちばん下の小さな問いかけ（24文字まで）
  cast   登場人物の見た目（英語）。ふだんは書かない（いつもの親子になる）

絵: 1回で4コマを描かせて切り分け、assets/bamen/<名前>/ に保存する（同じ説明なら使い回す）。
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from pathlib import Path

from . import art, config, imagegen

CSS = (Path(__file__).resolve().parent / "bamen.css").read_text(encoding="utf-8")
CAST = ("PARENT: a Japanese parent in their thirties with short brown bobbed hair, cream sweater, beige coat and dark-blue jeans. "
        "CHILD: a chubby-cheeked 3-year-old with short brown hair, a red hoodie and dark trousers")
PART_KEYS = {"kid", "say", "why", "art"}
LIMITS = {"ng": {"kid": 12, "say": 9, "why": 14}, "ok": {"kid": 12, "say": 11, "why": 17}}


def is_bamen(data: dict) -> bool:
    slides = data.get("slides") or []
    return bool(slides) and isinstance(slides[0], dict) and slides[0].get("layout") == "bamen"


def _parts(data: dict) -> list[dict]:
    s = data["slides"][0]
    return [s["ng"], *s["ok"]]


# ---------- 絵 ----------

def art_paths(data: dict) -> list[Path]:
    s = data["slides"][0]
    raw = json.dumps([s.get("cast"), s["place"], [p["art"] for p in _parts(data)]], ensure_ascii=False)
    d = art.ASSETS / "bamen" / hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    return [d / f"p{i}.jpg" for i in range(1, 5)]


def missing(data: dict) -> bool:
    return is_bamen(data) and not all(p.exists() for p in art_paths(data))


def prompt(data: dict) -> str:
    s = data["slides"][0]
    lines = "\n".join(f"Panel {i}: {p['art'].strip().rstrip('.')}." for i, p in enumerate(_parts(data), 1))
    return ("A picture sheet laid out as a strict grid of 2 columns and 2 rows: exactly four equal landscape panels (each 3:2, "
            "wider than tall), separated by plain white gutters of equal width. Panels are read left to right, top row first. "
            f"Art style for every panel: {imagegen.ICON_STYLES['clay']}, full detailed scene filling the whole panel. "
            f"Every panel shows {s['place'].strip().rstrip('.')}. Recurring characters, drawn exactly the same in every panel: "
            f"{(s.get('cast') or CAST).rstrip('.')}. Waist-up shots: both faces are large, fully visible, at a similar height, near the "
            "vertical middle and close to the horizontal center, with clear space above the heads. "
            "Facial expressions are big and easy to read on a small phone. Nobody is hit, grabbed or hurt. "
            "No speech bubbles. Do not depict any real, identifiable person or brand.\n" + lines)


def ensure(items: list[tuple[dict, dict]], log=print) -> None:
    """足りない絵を Gemini で作る（コマ割りがくずれたら1回だけ描き直す）。"""
    for data, _cfg in items:
        if not missing(data):
            continue
        if not imagegen.api_key():
            log("🎨 場面の表の絵が足りませんが、GEMINI_API_KEY が無いので絵なしで作ります")
            return
        log(f"🎨 場面の表の絵を作ります: {data.get('title', '')}")
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                sheet = Path(tmp) / "sheet.jpg"
                if not imagegen.generate(prompt(data), sheet, aspect="3:2", size="2K", kind="comic", log=log):
                    break
                pieces = imagegen.slice_grid(sheet, 2, 2)
            if len(pieces) == 4:
                for piece, path in zip(pieces, art_paths(data)):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    piece.save(path, quality=88)
                break
            log("  ⚠️ コマ割りが想定と違いました")


def state(data: dict) -> dict:
    """画像を作り直すかどうかの指紋に入れるもの（作り方と、できている絵）。"""
    here = Path(__file__).resolve().parent
    code = hashlib.sha256((here / "bamen.py").read_bytes() + (here / "bamen.css").read_bytes()).hexdigest()[:12]
    return {"code": code, "art": [str(p.relative_to(config.ROOT)) for p in art_paths(data) if p.exists()]}


# ---------- 画像 ----------

def build_html(data: dict, cfg: dict) -> str:
    from .templates import esc

    s = data["slides"][0]
    uris = [art.data_uri(p) for p in art_paths(data)]
    rows = ""
    for i, (p, uri) in enumerate(zip(_parts(data), uris)):
        pic = f'<img src="{uri}">' if uri else ""
        mark = f"<i>{i}</i>" if i else '<i class="x">✕ つい言う</i>'
        rows += (f'<div class="r {"ok" if i else "ng"}"><div class="im">{pic}{mark}</div><div class="t">'
                 f'<span class="c">子「{esc(p["kid"])}」</span><span class="p">「{esc(p["say"])}」</span>'
                 f'<span class="y">{"" if i else "→ "}{esc(p["why"])}</span></div></div>')
    bg = next((u for u in uris[1:] if u), "")
    back = f'<img class="bg" src="{bg}">' if bg else ""
    pr = '<div class="pr">PR</div>' if data.get("pr") else ""
    ask = f'<small>{esc(s["ask"])}</small>' if s.get("ask") else ""
    return (f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<section class="bamen">{back}<div class="w">{pr}<h1>{esc(s["title"])}</h1>{rows}'
            f'<div class="f">{esc(cfg.get("matome_follow") or "フォローで毎日とどく")}{ask}</div></div></section></body></html>')


# はみ出したら少しだけ（85%まで）小さくし、それでも入らない言葉を返す
FIT_JS = """() => [...document.querySelectorAll('h1,.c,.p,.y,.f')].filter(e => {
  const size = parseFloat(getComputedStyle(e).fontSize), box = e.closest('.t');
  const over = () => e.scrollWidth > e.clientWidth + 1 || (box && box.scrollHeight > box.clientHeight + 1);
  for (let k = 1; over() && k > 0.85; k -= 0.03) e.style.fontSize = size * k + 'px';
  return over();
}).map(e => e.innerText)"""


async def render(page, folder: Path, data: dict, cfg: dict) -> list[str]:
    """slide01.jpg を作る。はみ出した言葉があれば返す。"""
    await page.set_content(build_html(data, cfg), wait_until="load")
    await page.evaluate("document.fonts.ready")
    over = await page.evaluate(FIT_JS)
    for old in folder.glob("slide*.jpg"):
        old.unlink()
    await (await page.query_selector("section.bamen")).screenshot(path=str(folder / "slide01.jpg"), type="jpeg", quality=92)
    return over


# ---------- チェック ----------

def _plain(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def _english(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.isascii()


def check(where: str, s: dict, errors: list[str]) -> None:
    ng, ok = s.get("ng"), s.get("ok")
    if not isinstance(s.get("title"), str) or len(re.split(r"<br\s*/?>", s["title"])) != 2:
        errors.append(f"{where}: title は <br> で区切って2行にしてください")
    if not _english(s.get("place")):
        errors.append(f"{where}: place（場所）を英語で書いてください")
    if "cast" in s and not _english(s["cast"]):
        errors.append(f"{where}: cast（登場人物の見た目）を英語で書いてください")
    if "ask" in s and (not isinstance(s["ask"], str) or len(_plain(s["ask"])) > 24):
        errors.append(f"{where}: ask は24文字までにしてください")
    if not isinstance(ok, list) or len(ok) != 3:
        errors.append(f"{where}: ok（伝わる返し）は3つにしてください")
        ok = ok if isinstance(ok, list) else []
    for name, kind, p in [("ng", "ng", ng)] + [(f"ok の{k}つ目", "ok", p) for k, p in enumerate(ok, 1)]:
        if not isinstance(p, dict) or set(p) != PART_KEYS or not all(isinstance(v, str) and v.strip() for v in p.values()):
            errors.append(f"{where} の {name}: {{kid, say, why, art}} の4つを書いてください")
            continue
        if not _english(p["art"]):
            errors.append(f"{where} の {name}: art（絵の説明）を英語で書いてください")
        if any(c in p["kid"] + p["say"] for c in "「」"):
            errors.append(f"{where} の {name}: 「」は自動で付くので、kid と say には書かないでください")
        lines = re.split(r"<br\s*/?>", p["say"])
        if len(lines) > 2:
            errors.append(f"{where} の {name}: say は2行までにしてください")
        for key, texts in (("kid", [p["kid"]]), ("say", lines), ("why", [p["why"]])):
            limit = LIMITS[kind][key]
            if any(len(_plain(t)) > limit for t in texts):
                errors.append(f"{where} の {name}: {key} は1行{limit}文字までにしてください")

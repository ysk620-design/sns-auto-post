"""選ぶ型の1枚まとめ（layout "pick"。縦長 1080×1920。理性テストのアカウントの主力。type "reel_only" で使う）。

題そのものが質問で、見た人が番号で答える。項目:
  title  2行。2行目を <span class="hl">…</span> で強調する（1行は10文字まで）
  tag    右上の小さな言葉（「香り編」など）
  look   絵の見せ方
           scene     人物の場面（マス目いっぱいの絵の下に言葉）。はじめから決まっている形
           photo     素材の写真（左に絵、右に言葉。sub が上に出る）
           distance  2人の横顔を近づけていく6段（絵は決まったものを使うので art は書かない）
  cols   横に並べる数（2か3。distance では使わない）
  items  2〜6個。各 {label, sub, art}。art は絵の説明（英語）。distance は {cm, label}
  ask    下の帯の問いかけ

絵: 1回で全部のマスを描かせて切り分け、assets/pick/<名前>/ に保存する（同じ説明なら使い回す）。
人物の見た目は accounts/*.json の art.cast でそろえる。人物は大人だけ・肌を見せない服だけにする
（下の RULES を必ず付ける）。瓶や商品そっくりの絵も描かせない。
実名の商品を出す回で、紹介リンクで稼ぐときは post.json に "pr": true を書く（画像の上に PR が出る）。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import art, config

CSS = (Path(__file__).resolve().parent / "pick.css").read_text(encoding="utf-8")
LOOKS = ("scene", "photo", "distance")
DUO_DIR = art.ASSETS / "pick" / "duo"  # distance で使う2人の横顔（man.jpg / woman.jpg）
# 横顔の画像の高さを150pxにしたときの、鼻先の位置（左端から）
DUO_TIP = {"man": 81, "woman": 13}
# 並べ方: 項目の数と cols → (列, 行, 絵全体の縦横比, 1コマの形)
GRIDS = {(2, 2): (2, 1, "1:1", "taller than wide (1:2)"), (4, 2): (2, 2, "3:2", "wider than tall (3:2)"),
         (6, 2): (2, 3, "1:1", "wider than tall (3:2)"), (6, 3): (3, 2, "1:1", "taller than wide (2:3)")}
SCENE_STYLE = ("elegant modern romance webtoon illustration for adults, clean fine lines, soft cinematic night lighting in "
               "deep wine red, navy and warm gold, tasteful and wholesome")
PHOTO_STYLE = ("moody close-up still life photograph, dark wine-red background, warm golden side light, rich and luxurious, "
               "no people, no bottles, no packaging")
RULES = ("Every person is a clearly mature adult aged about 30 in modest, non-revealing clothes; nothing sexual, no beds, "
         "no swimwear, no underwear. No speech bubbles. Do not depict any real person, product or brand.")


def is_pick(data: dict) -> bool:
    slides = data.get("slides") or []
    return bool(slides) and isinstance(slides[0], dict) and slides[0].get("layout") == "pick"


def _slide(data: dict) -> dict:
    return data["slides"][0]


# ---------- 絵 ----------

def art_dir(data: dict, cfg: dict) -> Path | None:
    s = _slide(data)
    if s.get("look") == "distance":
        return None
    cast = (cfg.get("art") or {}).get("cast", "") if s.get("look", "scene") == "scene" else ""
    raw = json.dumps([s.get("look", "scene"), s.get("cols", 2), cast, [it.get("art") for it in s["items"]]], ensure_ascii=False)
    return art.ASSETS / "pick" / hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def art_paths(data: dict, cfg: dict) -> list[Path]:
    d = art_dir(data, cfg)
    return [d / f"p{i}.jpg" for i in range(1, len(_slide(data)["items"]) + 1)] if d else []


def missing(data: dict, cfg: dict) -> bool:
    return is_pick(data) and not all(p.exists() for p in art_paths(data, cfg))


def prompt(s: dict, cast: str) -> tuple[str, int, int, str]:
    cols, rows, aspect, shape = GRIDS[(len(s["items"]), int(s.get("cols", 2)))]
    photo = s.get("look") == "photo"
    who = "" if photo or not cast else f"Recurring characters, drawn the same in every panel they appear in: {cast.rstrip('.')}. "
    lines = "\n".join(f"Panel {i}: {str(it['art']).strip().rstrip('.')}." for i, it in enumerate(s["items"], 1))
    return (f"A page laid out as a strict grid of {cols} columns and {rows} rows: exactly {len(s['items'])} equal rectangular "
            f"panels, each {shape}, separated by plain white gutters of equal width. Style for every panel: "
            f"{PHOTO_STYLE if photo else SCENE_STYLE}. Leave some space above the heads. {RULES} {who}\n{lines}", cols, rows, aspect)


def ensure(items: list[tuple[dict, dict]], log=print) -> None:
    """足りない絵を Gemini で作る（コマ割りがくずれたら1回だけ描き直す）。"""
    import tempfile

    from . import imagegen

    for data, cfg in items:
        if not missing(data, cfg):
            continue
        if not imagegen.api_key():
            log("🎨 選ぶ型の絵が足りませんが、GEMINI_API_KEY が無いので絵なしで作ります")
            return
        text, cols, rows, aspect = prompt(_slide(data), (cfg.get("art") or {}).get("cast", ""))
        paths = art_paths(data, cfg)
        log(f"🎨 選ぶ型の絵を作ります: {data.get('title', '')}")
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                sheet = Path(tmp) / "sheet.jpg"
                if not imagegen.generate(text, sheet, aspect=aspect, size="2K", kind="comic", log=log):
                    break
                pieces = imagegen.slice_grid(sheet, cols, rows)
            if len(pieces) == len(paths):
                for piece, path in zip(pieces, paths):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    piece.save(path, quality=88)
                break
            log("  ⚠️ コマ割りが想定と違いました")


def state(data: dict, cfg: dict) -> dict:
    """画像を作り直すかどうかの指紋に入れるもの（作り方と、できている絵）。"""
    here = Path(__file__).resolve().parent
    code = hashlib.sha256((here / "pick.py").read_bytes() + (here / "pick.css").read_bytes()).hexdigest()[:12]
    return {"code": code, "art": [str(p.relative_to(config.ROOT)) for p in art_paths(data, cfg) if p.exists()]}


# ---------- 画像 ----------

def _distance(esc, items: list[dict]) -> str:
    man, woman = art.data_uri(DUO_DIR / "man.jpg"), art.data_uri(DUO_DIR / "woman.jpg")
    rows = ""
    for i, it in enumerate(items, 1):
        gap = 14 + 316 * (min(float(it["cm"]), 120) / 120) ** 0.85  # 近いほど差が見えるように、少し曲げる
        rows += (f'<div class="row"><div class="n">{i}</div><div class="d">{esc(it["cm"])}<small>cm</small></div>'
                 f'<img style="left:{560 - gap / 2 - DUO_TIP["man"]:.0f}px" src="{man}">'
                 f'<img style="left:{560 + gap / 2 - DUO_TIP["woman"]:.0f}px" src="{woman}">'
                 f'<div class="x">{esc(it["label"])}</div></div>')
    return f'<div class="r">{rows}</div>'


def build_html(data: dict, cfg: dict) -> str:
    from .templates import esc

    s, t = _slide(data), cfg["theme"]
    look, cols = s.get("look", "scene"), int(s.get("cols", 2))
    if look == "distance":
        body = _distance(esc, s["items"])
    else:
        cells = ""
        for i, (it, path) in enumerate(zip(s["items"], art_paths(data, cfg)), 1):
            uri = art.data_uri(path)
            pic = f'<img src="{uri}">' if uri else ""
            sub = f'<small>{esc(it["sub"])}</small>' if it.get("sub") else ""
            words = sub + esc(it["label"]) if look == "photo" else esc(it["label"]) + sub
            cells += f'<div class="c"><div class="n">{i}</div>{pic}<div class="t">{words}</div></div>'
        kind = f"g cols{cols}" + (" photo" if look == "photo" else "") + (" duo" if len(s["items"]) == 2 else "")
        body = f'<div class="{kind}" style="--cols:{cols}">{cells}</div>'
    pr = "<i>PR</i>" if data.get("pr") else ""
    tag = f'<span>{esc(s["tag"])}</span>' if s.get("tag") else "<span></span>"
    css_vars = (f'--main:{t["main"]};--ink:{t["base"]};--gold:{t["accent"]};--soft:{t["accent_soft"]};--card:{t.get("card", "#2a0d18")};'
                f'--glow1:{t.get("glow1", "#6b1631")};--glow2:{t.get("glow2", "#4a0f2a")}')
    return (f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<section class="pick" style="{css_vars}"><div class="w">'
            f'<div class="k"><b>{esc(cfg.get("series", ""))}</b>{pr}{tag}</div><h1>{esc(s["title"])}</h1>{body}'
            f'<div class="f">{esc(s.get("ask") or "あなたは何番？")}'
            f'<small>番号をコメントで教えて ｜ 診断は本文に ｜ 毎晩{cfg["post_hour_jst"]}時に1問</small></div></div></section></body></html>')


OVER_JS = """() => [...document.querySelectorAll('h1,.t,.x,.f')]
  .filter(e => e.scrollWidth > e.clientWidth + 1
            || (e.closest('.photo') && e.scrollHeight > e.clientHeight + 1)).map(e => e.innerText)"""


async def render(page, folder: Path, data: dict, cfg: dict) -> list[str]:
    """slide01.jpg を作る。はみ出した言葉があれば返す。"""
    await page.set_content(build_html(data, cfg), wait_until="load")
    await page.evaluate("document.fonts.ready")
    over = await page.evaluate(OVER_JS)
    for old in folder.glob("slide*.jpg"):
        old.unlink()
    await (await page.query_selector("section.pick")).screenshot(path=str(folder / "slide01.jpg"), type="jpeg", quality=92)
    return over


# ---------- チェック ----------

def check(where: str, s: dict, errors: list[str]) -> None:
    look, items, cols = s.get("look", "scene"), s.get("items"), s.get("cols", 2)
    if look not in LOOKS:
        errors.append(f"{where}: look は {'・'.join(LOOKS)} のどれかにしてください")
    if not isinstance(items, list) or not all(isinstance(it, dict) and it.get("label") for it in items):
        errors.append(f"{where}: items は {{label, sub, art}} を並べてください（distance は {{cm, label}}）")
        return
    if look == "distance":
        if not 4 <= len(items) <= 6 or not all(isinstance(it.get("cm"), int) and set(it) <= {"cm", "label"} for it in items):
            errors.append(f"{where}: distance の items は {{cm（数）, label}} を4〜6個にしてください")
        return
    if (len(items), cols) not in GRIDS:
        errors.append(f"{where}: items の数と cols の組み合わせは {', '.join(f'{n}個×{c}列' for n, c in GRIDS)} のどれかにしてください")
    for k, it in enumerate(items, 1):
        if set(it) - {"label", "sub", "art"}:
            errors.append(f"{where} の{k}個目: 使えるのは label・sub・art だけです")
        if not isinstance(it.get("art"), str) or not it["art"].isascii() or not it["art"].strip():
            errors.append(f"{where} の{k}個目: art（絵の説明）を英語で書いてください")

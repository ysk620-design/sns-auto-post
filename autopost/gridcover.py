"""プロフィールの一覧に出す、リールの表紙（cover.jpg・1080×1920）。

1枚まとめ（pop / tiles / tier）は表が細かく、一覧の小さなマスでは読めない。そこで一覧用に、
大きな文字だけの表紙を別に作り、投稿するときにリールの表紙（cover_url）として設定する。
リールを開いたときの中身（表）は今までどおり。

accounts/<アカウント>.json に "grid_cover": true があるアカウントだけで作る。
文字は1枚目のスライドから自動で決める（title の1行目と2行目・「N選」の数字・最初の1行の「✕ 直訳 → 正解」）。
自動で決めた文字が合わないときは、post.json に次のように書いて上書きできる（false で表紙を作らない）:
  "grid_cover": {"kicker": "それ、<em>通じません</em>", "main": "飲み会<br>の言いかえ", "num": "9",
                 "ng": "Dry cup!", "ok": "Cheers!"}
表紙だけ色を変えたいときは、accounts/<アカウント>.json の "grid_cover_theme"（base＝背景・ink＝文字・hot＝強調・
kicker＝小見出しの背景・bar＝上下の線）に書く。ないときは theme と同じ色。
プロフィールの一覧（3:4）では上下 240px が切れるので、中身は真ん中に置く。
"""
from __future__ import annotations

import html
import re

LAYOUTS = ("pop", "tiles", "tier")
_NUM = re.compile(r"\s*(\d+)\s*選\s*$")


def _plain(text) -> str:
    return re.sub(r"<[^>]+>", "", str(text or "")).strip()


def _em(text) -> str:
    """title の <span class="hl">…</span> を強調（<em>）にして、ほかのタグは外す。"""
    t = re.sub(r'<span class="hl">(.*?)</span>', lambda m: "\x01" + m.group(1) + "\x02", str(text or ""))
    t = html.escape(_plain(t))
    return t.replace("\x01", "<em>").replace("\x02", "</em>")


def _break(main: str) -> str:
    """「飲み会の言いかえ」→「飲み会<br>の言いかえ」（最初の「の」の前で折る）。"""
    k = main.find("の", 1)
    if k > 0:
        return main[:k] + "<br>" + main[k:]
    # 「の」がない長い題は、最後の「英語」「言い方」の前で折る（「一発でバレる<br>英語」）
    for tail in ("英語", "言い方", "言葉", "フレーズ"):
        if len(main) > 6 and main.endswith(tail):
            return main[: -len(tail)] + "<br>" + tail
    return main


def _latin(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]", text))


def derive(data: dict) -> dict | None:
    """表紙の文字（kicker / main / num / ng / ok）。作らない投稿は None。"""
    over = data.get("grid_cover")
    if over is False:
        return None
    slides = data.get("slides") or []
    s = slides[0] if slides and isinstance(slides[0], dict) else {}
    if isinstance(over, dict):
        out = {"kicker": "", "main": "", "num": "", "ng": "", "ok": ""}
        out.update({k: str(v) for k, v in over.items()})
        return out
    layout = s.get("layout")
    if layout not in LAYOUTS:
        return None
    lines = [x for x in re.split(r"<br\s*/?>", str(s.get("title") or "")) if _plain(x)]
    if not lines:
        return None
    ng = ok = ""
    if layout == "tier":
        tiers = [t for t in s.get("tiers") or [] if t.get("items")]
        kicker = "独断ランキング"
        main = _plain(lines[0])
        num = ""
        if len(tiers) >= 2:
            ok, ng = _plain(tiers[0]["items"][0].get("name")), _plain(tiers[-1]["items"][0].get("name"))
    else:
        kicker = _em(lines[0]) if len(lines) > 1 else ""
        main = _plain(lines[-1])
        m = _NUM.search(main)
        num = m.group(1) if m else ""
        main = _NUM.sub("", main)
        if layout == "pop":
            for it in s.get("items") or []:
                bad = re.sub(r"^[×✕xX]\s*", "", _plain(it.get("ng")))
                if bad and _latin(bad):
                    ng, ok = bad, _plain(it.get("right"))
                    break
        else:
            for t in s.get("tiles") or []:
                bad = re.split(r"[＝=]", _plain(t.get("a")))[0].strip()
                good = re.sub(r"^[◯○〇]\s*", "", _plain(t.get("b")))
                if bad and good and _latin(bad) and _latin(good):
                    ng, ok = bad, good
                    break
    return {"kicker": kicker, "main": _break(html.escape(main)), "num": num,
            "ng": html.escape(ng), "ok": html.escape(ok)}


def wanted(data: dict, cfg: dict) -> bool:
    return bool(cfg.get("grid_cover")) and data.get("type") == "reel_only" and derive(data) is not None


CSS = """*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;font-family:'Noto Sans CJK JP',sans-serif}
.c{width:1080px;height:1920px;background:var(--base);display:flex;flex-direction:column;align-items:center;
  justify-content:center;gap:44px;position:relative;padding:0 50px}
.c::before,.c::after{content:"";position:absolute;left:0;right:0;height:22px;background:var(--bar)}
.c::before{top:240px}.c::after{bottom:240px}
.k{font-size:76px;font-weight:900;color:var(--ink);background:var(--kick);border:6px solid var(--ink);border-radius:999px;
  padding:14px 50px;white-space:nowrap;max-width:none}
.k em,.m em{font-style:normal;color:var(--hot)}
.m{display:flex;flex-direction:column;align-items:center;font-weight:900;color:var(--ink);line-height:1.08;letter-spacing:-.04em}
.m span{display:block;font-size:196px;white-space:nowrap}
.n{font-size:330px;font-weight:900;color:var(--hot);line-height:.85;letter-spacing:-.05em}
.n small{font-size:150px;color:var(--ink)}
.ex{display:flex;flex-direction:column;align-items:center;gap:6px;font-weight:900;line-height:1.15;text-align:center}
.ex s{font-size:70px;color:#9aa1b0;text-decoration-thickness:8px;text-decoration-color:var(--hot);white-space:nowrap}
.ex b{font-size:86px;color:var(--hot);white-space:nowrap}
"""

# 1行ずつ、横幅に収まるまでその行の文字を小さくする（単語の途中で折り返さない）。
# そのあと、全体の高さが一覧の枠（3:4）に収まらなければ、全体を小さくする
FIT_JS = """
() => {
  const c = document.querySelector('.c');
  for (const el of c.querySelectorAll('.k, .m span, .ex s, .ex b')) {
    let fs = parseFloat(getComputedStyle(el).fontSize);
    const min = el.matches('.m span') ? 96 : 40;
    while (el.getBoundingClientRect().width > 980 && fs > min) { fs -= 4; el.style.fontSize = fs + 'px'; }
  }
  const area = () => { let h = 0; for (const el of c.children) h += el.getBoundingClientRect().height; return h; };
  let z = 1;
  while (area() + 44 * (c.children.length - 1) > 1360 && z > 0.5) {
    z = Math.round((z - 0.04) * 100) / 100;
    for (const el of c.children) el.style.zoom = String(z);
  }
  return z;
}
"""


def build_html(data: dict, cfg: dict) -> str:
    d = derive(data) or {}
    t = {**cfg.get("theme", {}), **(cfg.get("grid_cover_theme") or {})}
    ink, hot, base = t.get("ink", t.get("main", "#1f2a44")), t.get("hot", "#e5322d"), t.get("base", "#fbf7f0")
    parts = []
    if d.get("kicker"):
        parts.append(f'<p class="k">{d["kicker"]}</p>')
    lines = "".join(f"<span>{x}</span>" for x in re.split(r"<br\s*/?>", d.get("main", "")) if x)
    parts.append(f'<p class="m">{lines}</p>')
    if d.get("num"):
        parts.append(f'<p class="n">{html.escape(d["num"])}<small>選</small></p>')
    if d.get("ng") and d.get("ok"):
        parts.append(f'<div class="ex"><s>{d["ng"]}</s><b>→ {d["ok"]}</b></div>')
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body><div class="c" style="--ink:{ink};--hot:{hot};--base:{base};--kick:{t.get("kicker", "#fff")};--bar:{t.get("bar", ink)}">{"".join(parts)}</div></body></html>')


async def render(page, folder, data: dict, cfg: dict) -> None:
    """cover.jpg を作る（page は 1080 幅のページ。高さは 1920 にしてから撮る）。"""
    await page.set_viewport_size({"width": 1080, "height": 1920})
    await page.set_content(build_html(data, cfg), wait_until="load")
    await page.evaluate("document.fonts.ready")
    await page.evaluate(FIT_JS)
    await page.screenshot(path=str(folder / "cover.jpg"), type="jpeg", quality=92,
                          clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
    await page.set_viewport_size({"width": 1080, "height": 1350})

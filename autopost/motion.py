"""動く図解のリール（layout "motion"。縦長 1080×1920・約10秒。type "reel_only" で使う）。

線が伸びて、数字が増えて、最後に結果がドンと出る。絵は使わず、コードだけで描く（Gemini の費用はかからない）。
数字は全部プログラムが計算するので、画面の数字とグラフがずれない。項目:

  title    つかみ。2行（<br> で区切る。1行は10文字まで）。最初のコマから出る
  kicker   上の小さな帯（任意。16文字まで）
  years    何年分を動かすか（1〜60）
  lines    1〜2本。各 {"label": 7文字まで, "monthly": 毎月の額（万円）, "rate": 年の利回り%（省略は0）, "start": はじめの額（万円）}
           rate は毎月の複利（年の利回り÷12）で計算する。使ったお金の合計は rate を書かない
  goal     目標の横線（任意）{"value": 万円, "label": "1億円"}
  result   最後に出る結果 {"top": 上の言葉, "big": 大きな言葉, "sub": 下の言葉（任意）}
           中に書ける計算ずみの言葉: {a} {b} ＝1本目・2本目の最後の額、{diff} ＝その差、
           {goal_a} {goal_b} ＝目標に届く年（切り上げ）、{years}
           **big には数字を直接書かず、この言葉を使う**（手で書くとグラフとずれる。月5万円のような前提は top・sub に書いてよい）
  note     計算の前提（小さく出る。32文字まで。rate を書いた回は必ず書く）
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

FPS = 30
GROW_FROM, GROW_TO, TOTAL = 0.1, 5.6, 10.0  # 線が伸び始める・伸び終わる・動画の終わり（秒）
FOLLOW_AT = 8.2  # フォローの帯を出す時刻
COVER_AT = 3.6  # 表紙にするコマ（結果が出る前。答えは見せない）
LINE_KEYS = {"label", "monthly", "rate", "start"}
TOKEN = re.compile(r"\{(\w+)\}")


def is_motion(data: dict) -> bool:
    slides = data.get("slides") or []
    return bool(slides) and isinstance(slides[0], dict) and slides[0].get("layout") == "motion"


# ---------- 計算 ----------

def amounts(line: dict, years: int) -> list[float]:
    """月ごとの額（万円）。0か月目から years×12 か月目まで。"""
    r, v = float(line.get("rate", 0)) / 100 / 12, float(line.get("start", 0))
    out = [v]
    for _ in range(int(years) * 12):
        v = v * (1 + r) + float(line["monthly"])
        out.append(v)
    return out


def yen(man: float) -> str:
    """万円 → 「1億2,345万円」。"""
    n = math.floor(man + 0.5)  # 画面側（JavaScript の Math.round）と同じ丸め方
    if n < 10000:
        return f"{n:,}万円"
    oku, rest = divmod(n, 10000)
    return f"{oku}億円" if not rest else f"{oku}億{rest:,}万円"


def tokens(s: dict) -> dict[str, str]:
    series = [amounts(ln, s["years"]) for ln in s["lines"]]
    out = {"years": f"{s['years']}年", "a": yen(series[0][-1])}
    if len(series) > 1:
        out["b"] = yen(series[1][-1])
        out["diff"] = yen(abs(series[0][-1] - series[1][-1]))
    if s.get("goal"):
        for name, vals in zip("ab", series):
            month = next((i for i, v in enumerate(vals) if v >= s["goal"]["value"]), None)
            if month is not None:
                out[f"goal_{name}"] = f"{math.ceil(month / 12)}年"
    return out


def fill(text: str, s: dict) -> str:
    known = tokens(s)
    return TOKEN.sub(lambda m: known[m.group(1)], text)


def state(data: dict, cfg: dict) -> dict:
    """作り直すかどうかの指紋に入れるもの。"""
    return {"code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12], "follow": cfg.get("reel_follow")}


# ---------- 画面 ----------

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;overflow:hidden;font-family:"Noto Sans CJK JP",sans-serif;font-weight:900}
.m{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--main);color:#fff}
canvas{position:absolute;inset:0}
.k{position:absolute;top:170px;left:0;right:0;text-align:center}
.k span{display:inline-block;background:var(--soft);color:var(--main);font-size:38px;padding:8px 34px;border-radius:99px}
h1{position:absolute;top:252px;left:40px;right:40px;text-align:center;font-size:98px;line-height:1.16;letter-spacing:-.03em;white-space:nowrap}
h1 .hl{color:var(--soft)}
.r{position:absolute;left:50px;right:50px;top:1160px;height:300px;background:var(--soft);color:var(--main);border-radius:40px;
   display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;white-space:nowrap;opacity:0}
.r .t{font-size:46px;line-height:1.3}.r .b{font-size:132px;line-height:1.12;letter-spacing:-.04em}.r .s{font-size:38px;line-height:1.35}
.n{position:absolute;left:40px;right:40px;top:1474px;text-align:center;font-size:26px;font-weight:700;color:rgba(255,255,255,.75)}
.f{position:absolute;left:50px;right:50px;top:1160px;height:300px;border-radius:40px;background:var(--main);border:8px solid var(--soft);
   display:flex;flex-direction:column;align-items:center;justify-content:center;white-space:nowrap;opacity:0}
.f small{font-size:46px}.f b{font-size:70px;color:var(--soft)}
.pr{position:absolute;top:170px;right:40px;font-size:34px;border:3px solid #fff;padding:2px 14px;border-radius:10px}
"""

JS = """
(()=>{const D=__DATA__, cv=document.querySelector('canvas'), c=cv.getContext('2d');
const X0=70,X1=1010,Y0=1040,Y1=600,F='"Noto Sans CJK JP"';
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)), out3=x=>1-Math.pow(1-x,3);
const back=x=>1+2.7*Math.pow(x-1,3)+1.7*Math.pow(x-1,2);
const yen=v=>{const n=Math.round(v);if(n<10000)return n.toLocaleString('en-US')+'万円';
  const o=Math.floor(n/10000),r=n%10000;return o+'億'+(r?r.toLocaleString('en-US')+'万':'')+'円'};
const M=D.series[0].length-1, at=(s,m)=>{const i=Math.floor(m);return i>=M?s[M]:s[i]+(s[i+1]-s[i])*(m-i)};
const show=(q,k,y=0)=>{const e=document.querySelector(q);if(!e)return;e.style.opacity=clamp(k*3);e.style.transform=`translateY(${y}px) scale(${.6+.4*back(clamp(k))})`};
function text(t,x,y,size,color,align='left',edge=0){c.font=`900 ${size}px ${F}`;c.textAlign=align;c.textBaseline='middle';
  if(edge){c.lineWidth=edge;c.strokeStyle=D.main;c.lineJoin='round';c.strokeText(t,x,y)}c.fillStyle=color;c.fillText(t,x,y)}
const month=t=>{const p=clamp((t-D.from)/(D.to-D.from));return M*(p<.5?2*p*p*.6+p*.4:1-(2*(1-p)*(1-p)*.6+(1-p)*.4))};
// 目標をこえる時刻（秒）。終わりぎわにこえても、演出が最後まで動くように時刻で管理する
const hitAt=D.hits.map(h=>{if(h==null)return null;let a=D.from,b=D.to;for(let i=0;i<30;i++){const q=(a+b)/2;month(q)>=h?b=q:a=q}return b});
window.seek=t=>{
  const m=month(t);
  const now=D.series.map(s=>at(s,m)), all=Math.max(...D.series.map(s=>s[M]),D.goal?D.goal.value:0);
  // 縦の目もりは、いまの一番高い所に合わせて広がっていく（最初から線が大きく動いて見える）
  const top=Math.min(all*1.08,Math.max(all*.22,Math.max(...now)*1.12)), right=Math.max(M*.22,m);
  const x=v=>X0+(X1-X0-70)*v/right, y=v=>Y0-(Y0-Y1)*v/top;
  const g=c.createRadialGradient(540,820,80,540,820,1050);g.addColorStop(0,'rgba(255,255,255,.13)');g.addColorStop(1,'rgba(0,0,0,.18)');
  c.clearRect(0,0,1080,1920);c.fillStyle=g;c.fillRect(0,0,1080,1920);
  c.strokeStyle='rgba(255,255,255,.13)';c.lineWidth=2;
  const step=[10,20,50,100,200,500,1000,2000,5000,10000,20000,50000].find(s=>top/s<=5)||100000;
  for(let v=step;v<top;v+=step){c.beginPath();c.moveTo(X0,y(v));c.lineTo(X1,y(v));c.stroke();if(!D.goal||v!==D.goal.value)text(yen(v),X0,y(v)-20,26,'rgba(255,255,255,.55)')}
  c.strokeStyle='rgba(255,255,255,.6)';c.lineWidth=4;c.beginPath();c.moveTo(X0,Y0);c.lineTo(X1,Y0);c.stroke();
  if(D.goal&&D.goal.value<=top){c.save();c.setLineDash([18,14]);c.strokeStyle='#fff';c.lineWidth=5;c.beginPath();c.moveTo(X0,y(D.goal.value));c.lineTo(X1,y(D.goal.value));c.stroke();c.restore();
    text('🏁 '+D.goal.label,X0,y(D.goal.value)-34,42,'#fff','left',10)}
  D.series.forEach((s,i)=>{const col=D.colors[i];c.beginPath();c.moveTo(x(0),y(s[0]));
    for(let k=1;k<=m;k++)c.lineTo(x(k),y(s[k]));c.lineTo(x(m),y(now[i]));
    c.strokeStyle=col;c.lineWidth=14;c.lineJoin=c.lineCap='round';c.stroke();
    c.lineTo(x(m),Y0);c.lineTo(x(0),Y0);c.closePath();c.globalAlpha=.16;c.fillStyle=col;c.fill();c.globalAlpha=1;
    c.beginPath();c.arc(x(m),y(now[i]),20+4*Math.sin(t*9),0,7);c.fillStyle=col;c.fill();c.lineWidth=6;c.strokeStyle='#fff';c.stroke()});
  D.series.forEach((s,i)=>{const col=D.colors[i];
    // 目標をこえた瞬間に、はじける粒と「〇年」の札
    const hit=D.hits[i];if(hit!=null&&t>=hitAt[i]){const gx=x(hit),gy=y(D.goal.value),a=clamp((t-hitAt[i])/.55);
      for(let k=0;k<16&&a<1;k++){const w=k*Math.PI/8;c.globalAlpha=1-a;c.beginPath();c.arc(gx+Math.cos(w)*150*out3(a),gy+Math.sin(w)*150*out3(a),11,0,7);c.fillStyle=k%2?'#fff':col;c.fill()}
      c.globalAlpha=1;const z=back(clamp(a*2)), label=Math.ceil(hit/12)+'年', px=clamp(gx,X0+70,X1-70);
      c.save();c.translate(px,gy+70);c.scale(z,z);c.fillStyle=col;c.beginPath();c.roundRect(-78,-36,156,72,20);c.fill();text(label,0,0,46,D.main,'center');c.restore()}
  });
  // 伸びている間の、いまの額（線の色とそろえる）
  const n=D.series.length;
  // 結果が出る瞬間の紙ふぶき
  const e=t-D.to-.2;if(e>0&&e<2.4)for(let k=0;k<70;k++){const h=(k*137.5)%360*Math.PI/180,v=420+(k*97)%620;
    const px=540+Math.cos(h)*v*(1-Math.exp(-e*2.2)),py=1200+Math.sin(h)*v*(1-Math.exp(-e*2.2))+260*e*e;
    c.save();c.globalAlpha=clamp((2.4-e)/.8);c.translate(px,py);c.rotate(e*5+k);c.fillStyle=[D.colors[0],D.colors[1],'#fff'][k%3];c.fillRect(-9,-15,18,30);c.restore()}
  text(Math.floor(m/12+1e-6)+'年',X1,560,72,'#fff','right');
  c.save();c.globalAlpha=1-clamp((t-D.to-.1)/.12);
  D.labels.forEach((l,i)=>{const cy=1180+i*(n>1?130:0)+(n>1?0:60);
    c.fillStyle=D.colors[i];c.beginPath();c.arc(90,cy,20,0,7);c.fill();
    text(l,128,cy,n>1?50:56,'#fff');text(yen(now[i]),X1,cy,n>1?88:110,D.colors[i],'right')});c.restore();
  show('.r',(t-D.to-.15)/.35); show('.f',(t-D.follow)/.3);
};
window.seek(0);})();
"""


def build_html(data: dict, cfg: dict) -> str:
    from .templates import esc

    s, th = data["slides"][0], cfg["theme"]
    series = [amounts(ln, s["years"]) for ln in s["lines"]]
    goal = s.get("goal")
    hits = [next((i for i, v in enumerate(vals) if goal and v >= goal["value"]), None) for vals in series]
    payload = {"series": [[round(v, 3) for v in vals] for vals in series], "labels": [ln["label"] for ln in s["lines"]],
               "goal": goal, "hits": hits, "colors": [th["accent_soft"], "#ff8a7a"], "main": th["main"],
               "from": GROW_FROM, "to": GROW_TO, "follow": FOLLOW_AT}
    js = JS.replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c"))
    r = s["result"]
    sub = f'<div class="s">{esc(fill(r["sub"], s))}</div>' if r.get("sub") else ""
    kicker = f'<div class="k"><span>{esc(s["kicker"])}</span></div>' if s.get("kicker") else ""
    follow = (f'<div class="f"><small>フォローすると</small><b>{esc(cfg["reel_follow"])}</b></div>'
              if cfg.get("reel_follow") else "")
    pr = '<div class="pr">PR</div>' if data.get("pr") else ""
    return (f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>:root{{--main:{th["main"]};--soft:{th["accent_soft"]}}}{CSS}'
            f'</style></head><body><section class="m"><canvas width="1080" height="1920"></canvas>{kicker}{pr}<h1>{esc(s["title"])}</h1>'
            f'<div class="r"><div class="t">{esc(fill(r["top"], s))}</div><div class="b">{esc(fill(r["big"], s))}</div>{sub}</div>'
            f'<div class="n">{esc(s.get("note", ""))}</div>{follow}</section><script>{js}</script></body></html>')


# 横にはみ出したら少し小さくし、それでも入らない言葉を返す
FIT_JS = """() => [...document.querySelectorAll('h1,.r div,.f b,.n')].filter(e => {
  const size = parseFloat(getComputedStyle(e).fontSize), max = e.closest('.r,.f') ? 920 : 1000;
  const r = document.createRange(); r.selectNodeContents(e);
  const wide = () => { const p = e.closest('.r,.f'), t = p && p.style.transform; if (p) p.style.transform = 'none';
    const w = r.getBoundingClientRect().width; if (p) p.style.transform = t; return w > max; };
  let k = 1; while (wide() && k > 0.7) { k -= 0.03; e.style.fontSize = size * k + 'px'; }
  return wide();
}).map(e => e.innerText)"""


def _audio(folder: Path, out: Path) -> None:
    """BGM に、結果が出る瞬間の「ドン」を足す。"""
    import numpy as np
    from scipy.io import wavfile

    from . import music
    from .story.bgm import SR, make_bgm

    n = int(SR * TOTAL)
    mix = music.bgm_array(folder, TOTAL, 0.8)
    mix = np.array(make_bgm(TOTAL + 0.5) * 0.45 if mix is None else mix, dtype=np.float32)[:n]
    if len(mix) < n:
        mix = np.pad(mix, ((0, n - len(mix)), (0, 0)))
    t = np.arange(int(SR * 0.5)) / SR
    don = 0.55 * np.sin(2 * np.pi * (60 * t + 9 * (1 - np.exp(-t * 18)))) * np.exp(-t * 8)
    i = int((GROW_TO + 0.2) * SR)
    mix[i:i + len(don)] += don[:, None]
    fade = int(SR * 0.6)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wavfile.write(out, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))


async def render(page, folder: Path, data: dict, cfg: dict) -> list[str]:
    """reel.mp4 と、表紙の slide01.jpg を作る。はみ出した言葉があれば返す。"""
    from .reel import ffmpeg_exe

    before = page.viewport_size
    broken: list[str] = []
    page.on("pageerror", lambda e: broken.append(str(e)))
    await page.set_viewport_size({"width": 1080, "height": 1920})
    await page.set_content(build_html(data, cfg), wait_until="load")
    await page.evaluate("document.fonts.ready")
    over = await page.evaluate(FIT_JS)
    if broken:
        raise RuntimeError(f"{folder.name}: グラフを描けませんでした（{broken[0]}）")
    for old in folder.glob("slide*.jpg"):
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        _audio(folder, wav)
        enc = subprocess.Popen(
            [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-i", str(wav),
             "-t", str(TOTAL), "-vf", "scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", str(folder / "reel.mp4")],
            stdin=subprocess.PIPE)
        for i in range(int(TOTAL * FPS)):
            await page.evaluate(f"seek({i / FPS:.4f})")
            enc.stdin.write(await page.screenshot(type="jpeg", quality=92))
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError(f"{folder.name}: 動く図解の動画を作れませんでした")
    await page.evaluate(f"seek({COVER_AT})")
    await page.screenshot(path=str(folder / "slide01.jpg"), type="jpeg", quality=92)
    await page.set_viewport_size(before)
    return over


# ---------- チェック ----------

def _num(v, low, high) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and low <= v <= high


def _text(v, limit: int) -> bool:
    return isinstance(v, str) and 0 < len(re.sub(r"<[^>]+>", "", v)) <= limit


def check(where: str, s: dict, errors: list[str]) -> None:
    before = len(errors)
    title = s.get("title")
    rows = re.split(r"<br\s*/?>", title) if isinstance(title, str) else []
    if len(rows) != 2 or not all(_text(r, 10) for r in rows):
        errors.append(f"{where}: title は <br> で区切って2行、1行10文字までにしてください")
    if "kicker" in s and not _text(s["kicker"], 16):
        errors.append(f"{where}: kicker は16文字までにしてください")
    if "note" in s and not _text(s["note"], 32):
        errors.append(f"{where}: note は32文字までにしてください")
    if not (_num(s.get("years"), 1, 60) and isinstance(s["years"], int)):
        errors.append(f"{where}: years は1〜60の整数にしてください")
    lines = s.get("lines")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 2:
        errors.append(f"{where}: lines は1〜2本にしてください")
        lines = []
    for i, ln in enumerate(lines, 1):
        if not (isinstance(ln, dict) and set(ln) <= LINE_KEYS and _text(ln.get("label"), 7) and _num(ln.get("monthly"), 0, 1000)
                and _num(ln.get("rate", 0), 0, 15) and _num(ln.get("start", 0), 0, 100000)):
            errors.append(f"{where}: lines の{i}本目は {{label（7文字まで）, monthly（万円）, rate（0〜15%）, start（万円）}} で書いてください")
        elif not (ln["monthly"] or ln.get("start")):
            errors.append(f"{where}: lines の{i}本目が0円のままです")
        elif ln.get("rate") and not s.get("note"):
            errors.append(f"{where}: rate を書いた回は、note に計算の前提（年〇%で増えた場合の計算 など）を書いてください")
    goal = s.get("goal")
    if goal is not None and not (isinstance(goal, dict) and set(goal) == {"value", "label"} and _num(goal["value"], 1, 1000000)
                                 and _text(goal["label"], 8)):
        errors.append(f"{where}: goal は {{value（万円）, label（8文字まで）}} で書いてください")
    r = s.get("result")
    if not (isinstance(r, dict) and {"top", "big"} <= set(r) <= {"top", "big", "sub"} and all(isinstance(v, str) and v for v in r.values())):
        errors.append(f"{where}: result は {{top, big, sub}} で書いてください")
    if len(errors) > before:
        return
    known = tokens(s)
    for key, limit in (("top", 20), ("big", 10), ("sub", 24)):
        text = r.get(key)
        if not text:
            continue
        bad = [t for t in TOKEN.findall(text) if t not in known]
        if bad:
            errors.append(f"{where}: result の {key} の {{{bad[0]}}} は計算できません（目標に届かない・2本目がない など。使えるもの: {', '.join(known)}）")
        elif not _text(fill(text, s), limit):
            errors.append(f"{where}: result の {key} は{limit}文字までにしてください（今は「{fill(text, s)}」）")
        elif key == "big" and re.search(r"\d", TOKEN.sub("", text)):
            errors.append(f"{where}: result の {key} に数字を直接書かず、{{a}} {{b}} {{diff}} {{goal_a}} などを使ってください（グラフとずれるため）")

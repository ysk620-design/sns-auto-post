"""試作：言いかえ育児の会話リール。場面の絵（art/）に、字幕・読み上げ・効果音を重ねて動画にする。

使い方: python prototypes/iikae-drama/make_reel.py <bedtime|silence> <出力.mp4>
声は make_voice.py が作った voice/*.wav を使う
"""
import asyncio
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter, resample_poly

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import art, render  # noqa: E402
from autopost.reel import ffmpeg_exe  # noqa: E402

SR, FPS = 44100, 30


def say(who, vid, show, gap=0.45, vol=1.0):
    """who: p=親 c=子 ／ vid: voice/ の音声ファイル名 ／ show: 字幕 ／ gap: 話し始めるまでの間（秒）"""
    return {"who": who, "vid": vid, "show": show, "gap": gap, "vol": vol}


NIGHT = "A calm Japanese kids bedroom at night with a small warm night light and futon"
STORIES = {
    "bedtime": {"title": "寝ない3歳児…<br><b>言い方を変えた結果</b>", "title_shots": 2, "bgm_from": 3, "shots": [
        {"img": 1, "shake": 3, "lines": [say("c", "b1", "まだねむくない！", 0.1), say("p", "b2", "もう、早く寝なさい！", 0.2)], "tail": 0.35},
        {"img": 2, "shake": 5, "lines": [say("c", "b3", "やーだー！", 0.1), say("p", "b4", "もう絵本読まないからね！", 0.2),
                                         say("c", "b5", "うわーん！", 0.1)], "tail": 0.2},
        {"bg": NIGHT, "card": "〜 次の日 〜", "dur": 1.4},
        {"img": 3, "label": "① 命令より、選ばせる", "lines": [say("p", "b6", "絵本、どっちにする？"), say("c", "b7", "んーとね…こっち！", 0.6)]},
        {"img": 4, "label": "② 終わりを先に伝える", "lines": [say("p", "b8", "2冊読んだら<br>電気おやすみね"), say("c", "b9", "うん、わかった！", 0.6)]},
        {"img": 5, "label": "③ 寝る合図を一緒に", "lines": [say("p", "b10", "電気さんに<br>おやすみ言える？"), say("c", "b11", "おやすみ…", 0.7)]},
        {"img": 6, "label": "保存して、今夜つかってね<br>フォローで、言いかえが毎日わかる", "tail": 2.2, "lines": [say("p", "b12", "おやすみ", 0.8)]},
    ]},
    "silence": {"title": "親がいちばん焦る<br><b>子どもの音</b>", "title_shots": 99, "shots": [
        {"img": 1, "dur": 2.0, "sfx": "play", "sound": "キャッキャッ♪"},
        {"img": 2, "dur": 2.4, "sfx": "play", "sound": "まてまてー！"},
        {"img": 3, "dur": 2.6, "card": "シーン…", "sfx": "quiet", "lines": [say("p", "s6", "…あれ？", 1.2)]},
        {"img": 4, "dur": 3.0, "card": "シーン…", "sfx": "quiet", "zoom": 0.16, "lines": [say("p", "s7", "静かすぎる…", 0.7)]},
        {"img": 5, "dur": 1.5, "shake": 14, "sound": "ダダダダッ！", "sfx": "run"},
        {"img": 6, "dur": 1.5, "zoom": 0.14},
        {"art": "found-2", "dur": 1.7, "lines": [say("c", "s5", "あ。", 0.5)]},
        {"art": "found-3", "dur": 1.8, "shake": 8, "lines": [say("p", "s8", "あーーっ！", 0.1)]},
        {"art": "found-5", "tail": 2.4, "label": "おうちでは、何されてた？<br>コメントで教えて", "lines": [say("c", "s9", "えへへ", 0.4)], "note": "静かなときは、だいたいやってる"},
    ]},
    "okashi": {"title": "呼んでも来ない子が<br><b>1秒で来る音</b>", "title_shots": 99, "bgm_from": 5, "shots": [
        {"img": 1, "tail": 1.1, "sfx": "blocks", "lines": [say("p", "k1", "おかたづけ、してー！", 0.1)], "after": "（聞こえてない）"},
        {"img": 2, "tail": 1.5, "sfx": "rustle", "lines": [say("p", "k2", "今のうちに…", 0.3)], "after": "カサッ"},
        {"img": 3, "dur": 1.1, "shake": 10, "sound": "ピクッ！", "sfx": "ping"},
        {"img": 4, "lines": [say("c", "k3", "なにたべてるの？", 0.4)]},
        {"img": 5, "lines": [say("p", "k4", "…なんにも？", 0.5)]},
        {"img": 6, "cap": "mid", "tail": 2.6, "note": "正解：お菓子の「カサッ」", "label": "おうちは、何の音で来る？<br>来ないときの言いかえは本文へ",
         "lines": [say("c", "k5", "チョコのにおい、する！", 0.3)]},
    ]},
    "omocha": {"title": "「買って！」で大泣き…<br><b>言い方を変えた結果</b>", "title_shots": 2, "bgm_from": 3, "shots": [
        {"img": 1, "cap": "foot", "shake": 4, "tail": 0.3, "lines": [say("c", "o1", "買って、買ってー！", 0.05), say("p", "o2", "買わないって<br>言ったでしょ！", 0.2)]},
        {"img": 2, "shake": 8, "tail": 0.2, "lines": [say("c", "b5", "うわーん！", 0.05, 0.75)]},
        {"img": 3, "dur": 1.1, "cap": "hi", "card": "〜 次の週 〜"},
        {"img": 3, "label": "① お店に入る前に、約束", "lines": [say("p", "o3", "今日は、見るだけの日だよ"), say("c", "o4", "はーい！", 0.5)]},
        {"img": 4, "label": "② 先に「欲しい」を受けとめる", "lines": [say("p", "o5", "かっこいいね。欲しいよね"), say("c", "o6", "うん、ほしい", 0.5)]},
        {"img": 5, "label": "③ 「ダメ」のかわりに、残す", "sfx": "shutter", "lines": [say("p", "o7", "写真とって、お誕生日<br>リストに入れよっか！"), say("c", "o8", "やったー！", 0.6)]},
        {"img": 6, "dur": 4.0, "label": "保存して、次の買い物でつかってね<br>フォローで、言いかえが毎日わかる<br><small>※効かない日もあります（笑）</small>"},
    ]},
    "jibun": {"title": "「自分でやる！」で<br><b>朝が終わる人へ</b>", "title_shots": 99, "bgm_from": 3, "shots": [
        {"img": 1, "lines": [say("c", "j1", "じぶんで、やるの！", 0.05), say("p", "j2", "えっ…じゃあ、お願い", 0.35)]},
        {"img": 2, "sfx": "tick", "card": "3分後…", "tail": 0.4, "lines": [say("c", "j3", "んー、んーっ！", 0.4)]},
        {"img": 3, "sfx": "tick", "card": "10分後…", "tail": 0.4, "lines": [say("p", "j4", "あの…そろそろ時間が…", 0.4)]},
        {"img": 4, "sfx": "ping", "tail": 1.3, "note": "靴、左右ぎゃく", "lines": [say("c", "j5", "できたー！", 0.2)]},
        {"img": 5, "lines": [say("p", "j6", "すごい！<br>自分で、できたね！", 0.3)]},
        {"img": 6, "dur": 5.0, "note": "急ぐ朝は、こう言いかえ", "label": "✕ 早くして！<br>◯ できた所まで、見せて<br>◯ 最後の1つだけ、手伝っていい？<br><small>何分まで待てる？コメントで教えて</small>"},
    ]},
    "toen": {"title": "「保育園いかない！」<br><b>言い方を変えた結果</b>", "title_shots": 2, "bgm_from": 3, "shots": [
        {"img": 1, "cap": "foot", "shake": 4, "tail": 0.3, "lines": [say("c", "t1", "ほいくえん、いかなーい！", 0.05), say("p", "t2", "もう、遅刻しちゃうよ！", 0.2)]},
        {"img": 2, "shake": 8, "tail": 0.2, "lines": [say("c", "b5", "うわーん！", 0.05, 0.75)]},
        {"img": 3, "dur": 0.9, "cap": "hi", "card": "〜 次の日 〜"},
        {"img": 3, "label": "① 気持ちを、先に言葉にする", "lines": [say("p", "t3", "まだ、おうちに<br>いたかったね"), say("c", "t4", "…うん", 0.6)]},
        {"img": 4, "label": "② 行くかどうかより、靴を選ぶ", "lines": [say("p", "t5", "くつ、どっちで行く？"), say("c", "t6", "あかいの！", 0.5)]},
        {"img": 5, "label": "③ 帰ってからの楽しみを約束", "lines": [say("p", "t7", "帰ったら、いっしょに<br>おやつ食べよっか"), say("c", "t8", "ぜったいだよ！", 0.5)]},
        {"img": 6, "tail": 2.8, "label": "休み明けに詰みそうな人へ送ってね<br>フォローで、言いかえが毎日わかる",
         "lines": [say("c", "t9", "いってきまーす！", 0.3), say("p", "t10", "いってらっしゃい", 0.4)]},
    ]},
    "tedori": {"title": "月給30万円の人から<br><b>1年で消える73万円</b>", "title_shots": 99, "shots": [
        {"img": 1, "tail": 0.5, "money": "300,000円", "lines": [say("p", "m1", "よっしゃ、月給30万！", 0.05)]},
        {"img": 2, "sfx": "coins", "shake": 6, "minus": "厚生年金　− 27,450円", "money": "272,550円", "lines": [say("c", "m2", "年金でーす", 0.2), say("p", "m3", "えっ、そんなに？", 0.4)]},
        {"img": 3, "sfx": "coins", "minus": "健康保険　− 14,850円", "money": "257,700円", "tail": 1.0, "lines": [say("c", "m4", "健康保険です", 0.2)]},
        {"img": 4, "sfx": "coins", "minus": "住民税　約 − 12,500円", "money": "約245,200円", "lines": [say("c", "m5", "住民税です。去年の分ね", 0.2)]},
        {"img": 5, "sfx": "coins", "minus": "所得税・雇用保険など　約 − 6,200円", "money": "約239,000円", "lines": [say("c", "m6", "所得税も、いただきます", 0.2)]},
        {"img": 6, "tail": 4.0, "note": "毎月 約6万1千円 引かれてる", "money": "約23.9万円<small>※40歳未満・独身・賞与なしの目安</small>", "label": "いちばんイヤなのは、どれ？<br><small>申請で戻るお金は、フォローで毎日わかる</small>", "lines": [say("p", "m7", "…23万9千円？", 0.8)]},
    ]},
}


LIMIT = {"b1": 1.9, "b5": 1.7}  # 長すぎる笑い声・泣き声は、途中で小さくして切る


def wav(vid):
    rate, x = wavfile.read(HERE / "voice" / f"{vid}.wav")
    x = resample_poly(x.astype(np.float32) / 32768, SR, rate)
    on = np.nonzero(np.abs(x) > 0.012)[0]
    x = x[max(0, on[0] - 900): on[-1] + 4000]
    # 文の途中の長い無音は 0.4 秒までに詰める
    loud = np.nonzero(np.abs(x) > 0.012)[0]
    keep, most = np.ones(len(x), bool), int(SR * 0.4)
    for i in np.nonzero(np.diff(loud) > most)[0]:
        keep[loud[i] + most // 2: loud[i + 1] - most // 2] = False
    x = x[keep]
    if vid in LIMIT and len(x) > (n := int(SR * LIMIT[vid])):
        x = x[:n] * np.minimum(1, np.arange(n, 0, -1) / (SR * 0.35))
    return x / (np.sqrt(np.mean(x[np.abs(x) > 0.02] ** 2)) or 1) * 0.15


def put(track, at, x, g=1.0):
    s = int(at * SR)
    x = x[: max(0, len(track) - s)]
    track[s:s + len(x)] += x * g


def far(x):  # となりの部屋から聞こえる感じ
    return lfilter([0.12], [1, -0.88], x) * 1.6


def thump(f=75, d=0.1):
    t = np.arange(int(SR * d)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 38) * 0.8


def clack(rng, f):
    t = np.arange(int(SR * 0.09)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 60) * 0.16


def music_box(dur):
    """やさしいオルゴール風（自作）。"""
    out = np.zeros(int(SR * dur) + SR * 2)
    notes = [76, 79, 84, 79, 74, 79, 83, 79, 72, 76, 81, 76, 77, 81, 84, 81]
    for i in range(int(dur / 0.48)):
        f = 440 * 2 ** ((notes[i % 16] - 69) / 12)
        t = np.arange(int(SR * 1.4)) / SR
        put(out, i * 0.48, (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(6 * np.pi * f * t) * np.exp(-t * 6)) * np.exp(-t * 3.2) * 0.05)
    n = int(SR * dur)
    out = out[:n]
    k = int(SR * 0.8)
    out[-k:] *= np.linspace(1, 0, k)
    return out


def plan(story):
    """各場面の始まり・字幕の時間・音を決める。"""
    t, shots, sounds = 0.0, [], []
    for i, s in enumerate(story["shots"]):
        cur, caps = t + (0 if i == 0 else 0.08), []
        for ln in s.get("lines", []):
            x = wav(ln["vid"])
            cur += ln["gap"]
            sounds.append((cur, x * ln["vol"]))
            caps.append({"who": ln["who"], "html": ln["show"], "t0": 0 if i == 0 and not caps else cur})
            cur += len(x) / SR
        end = t + s["dur"] if "dur" in s else cur + s.get("tail", 0.6)
        shots.append({"t0": t, "t1": end, "t_after": cur - t + 0.25, "caps": caps, "title": i < story["title_shots"],
                      **{k: s.get(k) for k in ("img", "art", "bg", "card", "cap", "note", "after", "money", "minus", "label", "shake", "sound", "zoom", "hold", "sfx")}})
        t = end
    return shots, sounds, t


def ping(f=1320, d=0.5):
    t = np.arange(int(SR * d)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 9) * 0.16


def rustle(rng, d=0.35):
    """お菓子の袋の「カサッ」。"""
    n = int(SR * d)
    x = np.diff(rng.normal(0, 1, n + 1)) * (rng.random(n) ** 6) * np.sin(np.pi * np.arange(n) / n)
    return x * 0.55


def effects(a, rng, shots):
    for s in shots:
        t0, t1 = s["t0"], s["t1"]
        if s["sfx"] == "blocks":
            for at in np.arange(t0 + 0.1, t1 - 0.1, 0.42):
                put(a, at, clack(rng, rng.choice([700, 900, 1150])), 0.6)
        if s["sfx"] == "rustle":
            put(a, t0 + s["t_after"], rustle(rng), 1.2)
            put(a, t0 + s["t_after"] + 0.5, rustle(rng, 0.25), 1.0)
        if s["sfx"] == "ping":
            put(a, t0 + 0.05, ping())
            put(a, t0 + 0.17, ping(1760))
        if s["sfx"] == "tick":
            for i, at in enumerate(np.arange(t0 + 0.1, t1 - 0.1, 0.5)):
                put(a, at, clack(rng, 1500 if i % 2 else 1900), 0.9)
        if s["sfx"] == "shutter":
            put(a, t1 - 0.5, clack(rng, 2600), 1.2)
            put(a, t1 - 0.42, clack(rng, 1700), 1.2)
        if s["sfx"] == "coins":
            for k in range(7):
                put(a, t0 + 0.05 + k * 0.06 + rng.uniform(0, 0.03), ping(rng.uniform(2300, 3400), 0.22), 0.7)


def audio(name, story, shots, sounds, total):
    rng = np.random.default_rng(3)
    a = np.zeros(int(SR * total))
    if "bgm_from" in story:
        b0 = shots[story["bgm_from"]]["t0"]
        put(a, b0, music_box(total - b0))
    if name == "silence":
        for at, vid in [(0.05, "s1"), (1.2, "s2"), (2.1, "s3")]:
            put(a, at, far(wav(vid)), 1.4)
        play_end = shots[2]["t0"]
        for at in np.arange(0.2, play_end - 0.15, 0.23):
            put(a, at + rng.uniform(0, 0.08), far(clack(rng, rng.choice([900, 1250, 1600]))), 1.6)
        n = int(play_end * SR)
        a[n:] = 0
        a[n - SR // 2:n] *= np.linspace(1, 0, SR // 2) ** 1.5  # 声が遠のくように消える
        # 音が切れたと思われないように、部屋の空気の音・時計の針・心臓の音は、はっきり残す
        room = lfilter([0.04], [1, -0.96], rng.normal(0, 1, len(a))) * 0.05
        a += room
        quiet = [s for s in shots if s["sfx"] == "quiet"]
        for i, at in enumerate(np.arange(quiet[0]["t0"] + 0.1, quiet[-1]["t1"] - 0.1, 0.6)):
            put(a, at, clack(rng, 1500 if i % 2 else 1900), 1.3)
        for at in np.arange(quiet[-1]["t0"], quiet[-1]["t1"] - 0.2, 0.75):
            put(a, at, thump(130, 0.16), 0.5)
            put(a, at + 0.2, thump(115, 0.16), 0.35)
        for s in shots:
            if s["sfx"] == "run":
                for at in np.arange(s["t0"], s["t1"], 0.13):
                    put(a, at, thump(rng.uniform(140, 180)))
    else:
        effects(a, rng, shots)
    for at, x in sounds:
        put(a, at, x)
    return 0.89 * np.tanh(a / 0.89)  # 大きすぎる音を、割れないようになだらかに抑える


CSS = """*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden;background:#111;font-family:"Noto Sans CJK JP";font-weight:900}
.sh{position:absolute;inset:0;overflow:hidden;visibility:hidden}.sh img{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:50% 0;transform-origin:50% 48%}
.title{position:absolute;z-index:9;top:170px;left:130px;right:130px;background:#fff;border-radius:14px;text-align:center;font-size:68px;line-height:1.3;padding:16px 10px 20px;color:#222;box-shadow:0 6px 24px rgba(0,0,0,.25)}.title b{color:#e0245e}
.caps{position:absolute;left:60px;right:60px;top:1240px;text-align:center}.caps.up{top:290px}.caps.low{top:1420px}.caps.mid{top:510px}.caps.foot{top:1440px}.cp{visibility:hidden;font-size:76px;line-height:1.3;color:#fff;-webkit-text-stroke:18px #1c2440;paint-order:stroke fill;margin-bottom:6px}.cp.c{color:#fff;-webkit-text-stroke-color:#e0457b;font-size:70px}
.lb{display:inline-block;background:#ffd98a;color:#2b2b3a;font-size:54px;border-radius:12px;padding:8px 30px 12px;margin-top:20px;line-height:1.45}.lb small{font-size:42px}
.card{position:absolute;left:0;right:0;top:1230px;text-align:center;font-size:130px;color:#fff;-webkit-text-stroke:22px #1c2440;paint-order:stroke fill}.card.hi{top:480px;font-size:110px}.card.mid{top:850px;font-size:110px}
.snd{position:absolute;top:1290px;left:0;right:0;text-align:center;font-size:96px;color:#ffe14a;-webkit-text-stroke:20px #1c2440;paint-order:stroke fill;transform:rotate(-5deg)}.snd.note{top:400px;font-size:56px}
.after{position:absolute;top:1370px;left:0;right:0;text-align:center;font-size:92px;color:#ffe14a;-webkit-text-stroke:20px #1c2440;paint-order:stroke fill}
.minus{position:absolute;top:390px;left:0;right:0;text-align:center;font-size:58px;color:#fff;-webkit-text-stroke:18px #d92626;paint-order:stroke fill}
.money small{display:block;font-size:34px;line-height:1.2}.money{position:absolute;top:1550px;left:190px;right:190px;text-align:center;font-size:104px;color:#1c2440;background:#ffe14a;border-radius:24px;padding:2px 0 16px;line-height:1.25}"""

SEEK = """t=>{const S=window.S;S.forEach((s,i)=>{const e=document.getElementById('s'+i);const on=t>=s.t0&&(t<s.t1||i==S.length-1);e.style.visibility=on?'visible':'hidden';
if(!on){e.querySelectorAll('*').forEach(x=>x.style.visibility='');return}
const u=t-s.t0,d=s.t1-s.t0,p=s.hold?0:u/d,im=e.querySelector('img');const z=1.03+(s.zoom||.05)*p,k=(s.shake||0)*(1-.5*p);
im.style.transform=`scale(${z}) translate(${Math.sin(u*47)*k}px,${Math.cos(u*39)*k}px)`;
s.caps.forEach((c,j)=>{const el=document.getElementById(`c${i}_${j}`),v=t-c.t0;el.style.visibility=v>=-0.001?'visible':'hidden';const q=(i==0&&j==0)?1:Math.min(1,Math.max(0,v/.12));el.style.transform=`scale(${.75+.25*q})`});
const af=e.querySelector('.after');if(af)af.style.visibility=u>=s.t_after?'visible':'hidden';
const sn=e.querySelector('.snd');if(sn)sn.style.transform=`rotate(-5deg) scale(${1+.05*Math.sin(u*11)})`;});
document.querySelector('.title').style.visibility=S.some((s,i)=>s.title&&t>=s.t0&&(t<s.t1||i==S.length-1))?'visible':'hidden'}"""


def page_html(name, story, shots):
    def uri(p):
        return "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode()
    body = ""
    for i, s in enumerate(shots):
        img = art.bg_path(s["bg"]) if s["bg"] else HERE / "art" / f"{s['art'] or name + '-' + str(s['img'])}.jpg"
        body += f'<div class="sh" id="s{i}"><img src="{uri(img)}">'
        if s["card"]:
            body += f'<div class="card{" mid" if s["bg"] else " hi" if s["cap"] == "hi" else ""}">{s["card"]}</div>'
        for key in ("minus", "money", "after"):
            if s[key]:
                body += f'<div class="{key}" id="{key}{i}">{s[key]}</div>'
        if s["note"]:
            body += f'<div class="snd note">{s["note"]}</div>'
        if s["sound"]:
            body += f'<div class="snd">{s["sound"]}</div>'
        # 題が消えたあとの場面は、顔にかからないよう上に出す
        body += f'<div class="caps{" " + s["cap"] if s["cap"] else " up" if s["label"] and not s["title"] else " low" if s["card"] else ""}">' + "".join(f'<div class="cp {c["who"]}" id="c{i}_{j}">{c["html"]}</div>' for j, c in enumerate(s["caps"]))
        body += (f'<div class="lb">{s["label"]}</div>' if s["label"] else "") + "</div></div>"
    return (f'<meta charset="utf-8"><style>{CSS}</style><div class="title">{story["title"]}</div>{body}'
            f'<script>window.S={json.dumps(shots, ensure_ascii=False)};window.seek={SEEK}</script>')


async def frames(html, total, out, workers=4):
    from playwright.async_api import async_playwright
    n = round(total * FPS)
    async with async_playwright() as p:
        exe = render.chrome_path()
        b = await p.chromium.launch(**({"executable_path": exe} if exe else {}))

        async def run(k):
            pg = await b.new_page(viewport={"width": 1080, "height": 1920})
            await pg.set_content(html, wait_until="load")
            await pg.evaluate("Promise.all([document.fonts.ready,...[...document.images].map(i=>i.decode())])")
            for f in range(n * k // workers, n * (k + 1) // workers):
                await pg.evaluate("t=>window.seek(t)", f / FPS)
                await pg.screenshot(path=str(out / f"{f:05d}.jpg"), type="jpeg", quality=90)
        await asyncio.gather(*(run(k) for k in range(workers)))
        await b.close()


def main(name, dest):
    story = STORIES[name]
    shots, sounds, total = plan(story)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wavfile.write(tmp / "a.wav", SR, (audio(name, story, shots, sounds, total) * 32767).astype(np.int16))
        asyncio.run(frames(page_html(name, story, shots), total, tmp))
        # 静けさが見せ場の回は、小さい音が持ち上がらないように全体の音量だけを上げる
        af = "volume=2.2,alimiter=limit=0.85:level=false" if name == "silence" else "loudnorm=I=-15:TP=-1.5:LRA=11"
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "%05d.jpg"), "-i", str(tmp / "a.wav"),
                        "-af", af, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", str(dest)], check=True)
    print(name, round(total, 2), [(s["img"], round(s["t0"], 1)) for s in shots])


def mute(name, src, dest):
    """同じ画面で、声をなくして音楽だけにしたもの（声ありと見比べる用）。"""
    story = STORIES[name]
    shots, _, total = plan(story)
    with tempfile.TemporaryDirectory() as tmp:
        wavfile.write(Path(tmp) / "a.wav", SR, (music_box(total) * 32767).astype(np.int16))
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(src), "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a",
                        "-af", "loudnorm=I=-18:TP=-1.5", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                        "-movflags", "+faststart", str(dest)], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        mute(sys.argv[1], sys.argv[2], sys.argv[3])

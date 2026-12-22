"""試作：株のなんで？の動くリール（日経平均が上がった。でも…）。図・字幕・読み上げ・効果音を重ねて動画にする。

使い方: python prototypes/kabu-nande/make_reel.py <出力.mp4>
声は make_voice.py が作った voice/*.wav を使う
"""
import asyncio
import base64
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("drama_reel", HERE.parent / "iikae-drama" / "make_reel.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.HERE = HERE
SR, FPS, put = base.SR, base.FPS, base.put
SPEED = 1.18  # 声の高さは変えずに、少し速く読ませる


def wav(vid):
    """声を読み込み、前後の無音を落として、少し速くする。"""
    x = base.wav(vid)
    with tempfile.TemporaryDirectory() as tmp:
        wavfile.write(f"{tmp}/a.wav", SR, x.astype(np.float32))
        subprocess.run([base.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", f"{tmp}/a.wav", "-af", f"atempo={SPEED}",
                        "-c:a", "pcm_f32le", f"{tmp}/b.wav"], check=True)
        return wavfile.read(f"{tmp}/b.wav")[1]


CLAY = HERE.parents[1] / "assets" / "icons" / "clay"


def icon(prefix):
    path = sorted(CLAY.glob(prefix + "*.jpg"))[0]
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">'


def dots(n, hot, cold):
    """100個の点。hot 番目までを赤にする。"""
    return '<div class="dots">' + "".join(f'<i style="background:{"#e8352e" if k < hot else cold}"></i>' for k in range(n)) + "</div>"


# 各場面: html（data-c="n" は n 番目のセリフと同時に出す）と、セリフ [(声, 字幕, 話し始めるまでの間)]
SCENES = [
    {"html": f'<div class="news">今日のニュース</div><div class="mid">日経平均</div><div class="big red">+<span id="count">1,000</span><small>円</small></div>{icon("a-character-jumping-with-confetti")}',
     "lines": [("k1", "日経平均、1,000円高！", 0.15)], "sfx": "up"},
    {"html": f'<div class="demo">でも</div><div data-c="0" class="mid">わたしの株は</div><div data-c="0" class="big blue">マイナス</div>{icon("a-confused-character-with-a-sweat-drop")}',
     "lines": [("k2", "でも、わたしの株はマイナス…", 0.15), ("k3", "なんで？", 0.35)], "sfx": "down"},
    {"html": f'<div class="tag">手がかり①</div><div class="mid">見ているのは<br><b>225社</b>だけ</div>{dots(100, 6, "#d9d5c3")}<div class="cap" data-c="1">上場は約3,700社。<br>赤い分だけ＝約6%</div>',
     "lines": [("k4", "見ているのは、225社だけ", 0.2), ("k5", "上場している会社の、たった6%", 0.3)], "sfx": "pop"},
    {"html": '<div class="tag">手がかり②</div><div class="mid">株価が高い会社ほど<br><b>強く効く</b></div><div class="bars" data-c="0"><div><u style="height:400px;background:#e8352e"></u><b>500円</b><span>株価5万円が<br>1%動くと</span></div><div><u style="height:4px;background:#8d8a99"></u><b>5円</b><span>株価500円が<br>1%動くと</span></div></div>',
     "lines": [("k6", "株価が高い会社ほど、強く効く", 0.2), ("k7", "同じ1%でも、大きさが100倍違う", 0.3)], "sfx": "pop"},
    {"html": f'<div class="tag">手がかり③</div><div class="mid">数社が大きく上がると<br><b>全体も上がって見える</b></div>{dots(100, 30, "#5b8fd6")}<div class="cap"><em style="color:#e8352e">●</em> 上がった　<em style="color:#5b8fd6">●</em> 下がった<br><small>（イメージ）</small></div>',
     "lines": [("k8", "数社だけでも、平均は上がる", 0.2)], "sfx": "pop", "tail": 1.0},
    {"html": f'<div class="tag y">答え</div><div class="mid">日経平均は<br><b>「日本の株ぜんぶ」<br>ではない</b></div>{icon("a-character-snapping-fingers-with-a-light-bulb")}<div class="cap box" data-c="1">次は「TOPIX」も<br>見てみよう</div>',
     "lines": [("k9", "日本の株ぜんぶ、ではない", 0.2), ("k10", "保存して、次のニュースで", 0.35)], "sfx": "ding", "tail": 1.6},
]

CSS = """*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;font-family:"Noto Sans CJK JP";color:#1f1d2b;background:linear-gradient(#ffc800 0 270px,#fffbea 270px)}
.top{position:absolute;top:150px;left:0;right:0;text-align:center;font-size:66px;font-weight:900}
.sc{position:absolute;inset:0;padding:320px 70px 0;text-align:center;visibility:hidden}
.news{display:inline-block;background:#1f1d2b;color:#fff;font-size:56px;font-weight:700;padding:14px 44px;border-radius:16px;margin-bottom:30px}
.mid{font-size:80px;font-weight:900;line-height:1.35;white-space:nowrap}.mid b{color:#e8352e}.big{font-size:236px;font-weight:900;line-height:1.2;white-space:nowrap;letter-spacing:-6px}.big small{font-size:110px}.red{color:#e8352e}.blue{color:#2f6fc4;font-size:200px}
.demo{font-size:190px;font-weight:900;line-height:1.2;background:#1f1d2b;color:#ffc800;display:inline-block;padding:0 70px 20px;border-radius:30px;margin-bottom:30px}
.sc img{width:500px;border-radius:50%;margin-top:24px}.tag{display:inline-block;font-size:60px;font-weight:900;background:#1f1d2b;color:#ffc800;padding:12px 50px;border-radius:99px;margin-bottom:28px}.tag.y{background:#e8352e;color:#fff}.tag.y~img{width:360px}
.dots{display:grid;grid-template-columns:repeat(10,1fr);gap:15px;width:560px;margin:26px auto 16px}.dots i{aspect-ratio:1;border-radius:50%}
.cap{font-size:58px;font-weight:700;line-height:1.4}.cap em{font-style:normal}.cap small{font-size:40px;color:#6b6878}.cap.box{background:#ffc800;border-radius:24px;padding:18px;margin-top:20px}
.bars{display:flex;justify-content:center;gap:120px;height:730px;align-items:flex-end}.bars div{width:360px}.bars u{display:block;border-radius:16px 16px 0 0;transform-origin:bottom}.bars b{font-size:104px;font-weight:900;display:block}.bars span{font-size:48px;font-weight:700;line-height:1.4;display:block}
.sub{position:absolute;left:36px;right:36px;top:1490px;font-size:58px;font-weight:900;color:#fff;background:#1f1d2bee;border-radius:18px;padding:20px 8px 24px;text-align:center;white-space:nowrap;visibility:hidden}"""

SEEK = """t=>{const S=window.S,pop=v=>v<0?0:Math.min(1,v/.18),back=q=>q<=0?0:1+2.2*Math.pow(q-1,3)+1.2*Math.pow(q-1,2);
S.forEach((s,i)=>{const e=document.getElementById('s'+i),on=t>=s.t0&&(t<s.t1||i==S.length-1),u=t-s.t0;e.style.visibility=on?'visible':'hidden';
s.caps.forEach((c,j)=>{const n=s.caps[j+1],x=document.getElementById(`c${i}_${j}`);x.style.visibility=on&&(t>=c.t0||(i==0&&j==0))&&(!n||t<n.t0)?'visible':'hidden'});
if(!on)return;
e.querySelectorAll('[data-c]').forEach(x=>{const q=pop(t-s.caps[+x.dataset.c].t0);x.style.opacity=q;x.style.transform=`scale(${.7+.3*back(q)})`});
const first=e.querySelector('.demo,.tag');if(first){const q=pop(u);first.style.transform=`rotate(${first.className=='demo'?-4:0}deg) scale(${.5+.5*back(q)})`}
const im=e.querySelector('img');if(im)im.style.transform=`translateY(${Math.sin(u*(i==0?9:4))*(i==0?16:8)}px)`;
e.querySelectorAll('.dots i').forEach((d,k)=>{d.style.transform=`scale(${pop(u-.35-k*.009)*(k<(i==2?6:30)?1+.1*Math.sin(u*6):1)})`});
const b0=e.querySelector('.bars');if(b0){const v=Math.min(1,Math.max(0,(t-s.caps[0].t0-.5)/.8));e.querySelectorAll('.bars u').forEach(x=>x.style.transform=`scaleY(${1-Math.pow(1-v,3)})`)}
if(i==0)document.getElementById('count').textContent=Math.round(1000*(.9+.1*Math.min(1,u/.5))).toLocaleString()})}"""


def plan():
    t, scenes, sounds = 0.0, [], []
    for s in SCENES:
        cur, caps = t, []
        for vid, show, gap in s["lines"]:
            x = wav(vid)
            cur += gap
            caps.append({"t0": cur, "text": show})
            sounds.append((cur, x))
            cur += len(x) / SR
        end = cur + s.get("tail", 0.45)
        scenes.append({"t0": t, "t1": end, "caps": caps, "sfx": s["sfx"]})
        t = end
    return scenes, sounds, t


def tone(f, d, k=8.0, g=0.12):
    t = np.arange(int(SR * d)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * k) * g


def bgm(total):
    """軽いマリンバ風の伴奏（自作）。"""
    a = np.zeros(int(SR * total) + SR)
    for i in range(int(total / 0.3)):
        chord = [(60, 64, 67), (57, 60, 64), (65, 69, 72), (67, 71, 74)][(i // 8) % 4]
        put(a, i * 0.3, tone(440 * 2 ** ((chord[i % 3] - 69) / 12), 0.5, 9, 0.03))
    a = a[: int(SR * total)]
    a[-SR:] *= np.linspace(1, 0, SR)
    return a


def audio(scenes, sounds, total):
    a = bgm(total)
    for s in scenes:
        notes = {"up": (784, 988, 1175), "down": (392, 330, 262), "pop": (880,), "ding": (1047, 1319, 1568)}[s["sfx"]]
        for k, f in enumerate(notes):
            put(a, s["t0"] + k * 0.09, tone(f, 0.5, 9, 0.09))
    for at, x in sounds:
        put(a, at, x)
    return 0.89 * np.tanh(a / 0.89)


def main(dest):
    scenes, sounds, total = plan()
    body = "".join(f'<div class="sc" id="s{i}">{s["html"]}</div>' + "".join(
        f'<div class="sub" id="c{i}_{j}">{c["text"]}</div>' for j, c in enumerate(scenes[i]["caps"])) for i, s in enumerate(SCENES))
    html = (f'<meta charset="utf-8"><style>{CSS}</style><div class="top">株のなんで？</div>{body}'
            f"<script>window.S={json.dumps(scenes, ensure_ascii=False)};window.seek={SEEK}</script>")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wavfile.write(tmp / "a.wav", SR, (audio(scenes, sounds, total) * 32767).astype(np.int16))
        asyncio.run(base.frames(html, total, tmp))
        subprocess.run([base.ffmpeg_exe(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "%05d.jpg"), "-i", str(tmp / "a.wav"),
                        "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", str(dest)], check=True)
    print(round(total, 2), [round(s["t0"], 1) for s in scenes])


if __name__ == "__main__":
    main(sys.argv[1])

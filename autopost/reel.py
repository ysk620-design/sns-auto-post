"""スライド画像からリール動画（1080×1920・BGM付き・約30秒）を作る。

最初に全画面のつかみ画面、そのあと上に固定タイトル、その下でスライドが横に切り替わる形。
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

W, H = 1080, 1920
TOP = 240  # 上の固定タイトルの高さ
FADE = 0.25  # スライドの切り替えにかける秒数


def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg  # pip の imageio-ffmpeg に入っている ffmpeg を使う

    return imageio_ffmpeg.get_ffmpeg_exe()


def find_font() -> str:
    candidates = []
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans CJK JP:bold"], capture_output=True, text=True)
        candidates.append(out.stdout.strip())
    except FileNotFoundError:
        pass
    candidates += ["~/.local/share/fonts/NotoSansCJKjp-Bold.otf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
    for c in candidates:
        if c and Path(c).expanduser().exists() and re.search(r"CJK", c):
            return str(Path(c).expanduser())
    raise RuntimeError("日本語フォント（Noto Sans CJK JP）が見つかりません")


HOOK = 1.6  # 最初のつかみ画面の秒数


def durations(n: int) -> list[float]:
    """表紙のあとの各スライドの表示秒数（表紙はつかみ画面に置きかえるので数に入れない）。

    1枚を読み切れる長さ（約5秒、まとめ表は6秒）にする。全体で約30秒。
    """
    if n <= 1:
        return [3.0] * n
    return [5.0] + [5.0] * (n - 3) + [6.0, 3.0] if n >= 3 else [5.0, 3.0]


def default_title(data: dict) -> str:
    """reel_title が無いときの上部タイトル（キャプションの1行目）。"""
    first = str(data.get("caption", "")).strip().splitlines()[0] if data.get("caption") else ""
    return first[:24]


def _fit_font(draw, text: str, path: str, size: int, min_size: int, max_width: int):
    from PIL import ImageFont

    while True:
        font = ImageFont.truetype(path, size, index=0)
        if draw.textlength(text, font=font) <= max_width or size <= min_size:
            return font
        size -= 2


def _plain(text) -> str:
    text = re.sub(r"<br\s*/?>", "\n", str(text or ""), flags=re.I)
    return re.sub(r"<[^>]+>", "", text).strip()


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    lines = []
    for para in text.split("\n"):
        line = ""
        for ch in para:
            if line and draw.textlength(line + ch, font=font) > max_width:
                lines.append(line)
                line = ""
            line += ch
        if line:
            lines.append(line)
    return lines


def hook_frame(data: dict, title: str, theme: dict, font_path: str, out: Path) -> None:
    """最初の1.6秒に見せる、全画面のつかみ画面。表紙の言葉を大きく見せて「続きが気になる」形にする。"""
    from PIL import Image, ImageDraw, ImageFont

    cover = next((s for s in data.get("slides", []) if s.get("layout") == "cover"), {})
    parts = []  # (文字, 大きさ, 色, 前の余白)
    if cover.get("kicker"):
        parts.append((_plain(cover["kicker"]), 64, theme["accent_soft"], 0))
    parts.append((_plain(cover.get("top")) or title, 112, "#ffffff", 20))
    if cover.get("ng"):
        parts.append(("× " + _plain(cover["ng"]), 124, theme["accent"], 40))
    if cover.get("bottom"):
        parts.append((_plain(cover["bottom"]), 104, "#ffffff", 30))
    if cover.get("big"):
        parts.append((_plain(cover["big"]).replace("\n", ""), 230, theme["accent_soft"], 40))
    parts.append(("正解はこのあと ▼" if cover.get("ng") else "くわしくはこのあと ▼", 60, theme["muted"], 80))

    img = Image.new("RGB", (W, H), theme["main"])
    draw = ImageDraw.Draw(img)
    # 改行は表紙のとおり（<br>の位置）にして、はみ出す行は文字を小さくして1行に収める
    for scale in [x / 100 for x in range(100, 40, -5)]:  # 全体が画面に収まるまで小さくする
        blocks, total = [], 0
        for text, size, color, gap in parts:
            lines = [ln for ln in text.split("\n") if ln.strip()] or [""]
            px = int(size * scale)
            while px > 30:
                font = ImageFont.truetype(font_path, px, index=0)
                if max(draw.textlength(ln, font=font) for ln in lines) <= W - 100:
                    break
                px -= 4
            lh = int(px * 1.3)
            blocks.append((lines, font, color, int(gap * scale), lh))
            total += int(gap * scale) + lh * len(lines)
        if total <= H - 360:
            break
    y = (H - total) // 2
    for lines, font, color, gap, lh in blocks:
        y += gap
        for line in lines:
            draw.text((W // 2, y + lh // 2), line, font=font, fill=color, anchor="mm")
            y += lh
    img.save(out)


def _bgm(total: float, out: Path, volume: float = 0.5, key: str = "") -> bool:
    """BGMを書き出す。フリー音源（music.py）があればそれを、無ければ自作のBGMを使う。numpy などが無ければ無音にする。"""
    try:
        import numpy as np
        from scipy.io import wavfile

        from .story.bgm import SR, make_bgm
    except ImportError:
        return False
    from . import music

    # フリー音源は音量をそろえてある（-16 LUFS）ので、自作のBGMより少し大きめにする
    mix = music.bgm_array(key, total, min(1.0, volume * 1.8), mood="bright") if key else None
    if mix is None:
        mix = make_bgm(total)[: int(SR * total)] * volume
    mix = mix[: int(SR * total)]
    fade = int(SR * 0.8)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    wavfile.write(out, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    return True


def make_reel(folder: Path, title: str, subtitle: str, theme: dict, out_path: Path, data: dict | None = None) -> Path:
    """つかみ画面（1.6秒）→ 表紙以外のスライドを短めに切り替え → BGM付き、の約30秒のリールを作る。"""
    import json

    from PIL import Image, ImageDraw

    slides = sorted(Path(folder).glob("slide*.jpg"))
    if not slides:
        raise RuntimeError("スライド画像がありません")
    if data is None:
        data = json.loads((Path(folder) / "post.json").read_text(encoding="utf-8"))
    body = slides[1:] if len(slides) > 1 else slides
    durs = [HOOK] + durations(len(body))
    font_path = find_font()
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        frames = [tmpdir / "f00.png"]
        hook_frame(data, title, theme, font_path, frames[0])
        for i, path in enumerate(body, 1):
            canvas = Image.new("RGB", (W, H), theme["main"])
            with Image.open(path) as im:
                canvas.paste(im.convert("RGB").resize((W, 1350)), (0, TOP))
            frame = tmpdir / f"f{i:02d}.png"
            canvas.save(frame)
            frames.append(frame)

        banner = Image.new("RGBA", (W, TOP), theme["main"])
        draw = ImageDraw.Draw(banner)
        title_font = _fit_font(draw, title, font_path, 50, 34, W - 80)
        draw.text((W // 2, 110), title, font=title_font, fill="#ffffff", anchor="mm")
        if subtitle:
            sub_font = _fit_font(draw, subtitle, font_path, 34, 26, W - 80)
            draw.text((W // 2, 180), subtitle, font=sub_font, fill=theme["accent_soft"], anchor="mm")
        banner_path = tmpdir / "banner.png"
        banner.save(banner_path)

        k = len(frames)
        total = sum(durs) - FADE * (k - 1)
        music = tmpdir / "bgm.wav"
        args = [ffmpeg_exe(), "-y", "-loglevel", "error"]
        for frame, dur in zip(frames, durs):
            args += ["-loop", "1", "-t", str(dur), "-i", str(frame)]
        if _bgm(total + 0.5, music, key=Path(folder).name):
            args += ["-i", str(music)]
        else:
            args += ["-f", "lavfi", "-t", "120", "-i", "anullsrc=r=44100:cl=stereo"]
        args += ["-i", str(banner_path)]
        filters, prev, offset = [], "0:v", 0.0
        for i in range(1, k):
            offset += durs[i - 1] - FADE
            filters.append(f"[{prev}][{i}:v]xfade=transition=slideleft:duration={FADE}:offset={offset:.2f}[v{i}]")
            prev = f"v{i}"
        # 上のタイトル帯は、つかみ画面のあとから出す
        filters.append(f"[{prev}][{k + 1}:v]overlay=0:0:enable='gte(t,{HOOK - FADE:.2f})',format=yuv420p,fps=30[vout]")
        args += [
            "-filter_complex", ";".join(filters), "-map", "[vout]", "-map", f"{k}:a", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(out_path),
        ]
        subprocess.run(args, check=True)
    return Path(out_path)


def main(argv=None) -> int:
    """確認用: python -m autopost.reel <投稿フォルダ> <出力.mp4>"""
    import argparse

    from . import config, posts

    ap = argparse.ArgumentParser(description="投稿フォルダからリール動画を作る（確認用）")
    ap.add_argument("folder")
    ap.add_argument("out")
    args = ap.parse_args(argv)
    post = posts.Post.load(Path(args.folder))
    cfg = config.load_accounts()[post.account]
    title = post.data.get("reel_title") or default_title(post.data)
    make_reel(post.folder, title, (cfg.get("reel") or {}).get("subtitle", ""), cfg["theme"], Path(args.out), post.data)
    print(f"🎬 {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


STILL_SECONDS = 7.0  # 1枚まとめのリールの長さ。止めて読む・保存する・ループして見る前提なので短くする


def still_seconds(cfg: dict, day) -> float:
    """1枚まとめのリールの長さ。accounts/*.json の reel_only_seconds（例 [5, 7]）を2日ずつ順番に使う。
    読みきれない短さの方が、もう一度見る・保存するが増えるかを比べるため。
    （1日おきにすると、1日おきに試すデザインの違いと重なって比べられなくなるので、2日ずつにする）"""
    choices = cfg.get("reel_only_seconds") or [STILL_SECONDS]
    try:
        idx = (day.toordinal() // 2) % len(choices)
    except AttributeError:
        idx = 0
    return float(choices[idx])


FOLLOW_SECONDS = 1.6  # 最後の何秒にフォローのお誘いを出すか


def follow_banner(text: str, theme: dict | None, out: Path, lead: str = "フォローすると") -> Path:
    """リールの最後に重ねる「フォローすると…」の帯（透明の 1080×1920 の画像）。
    黒い締めの画面にすると「終わった」と思われて離れられるので、本文の上に帯を重ねるだけにする。"""
    from PIL import Image, ImageDraw, ImageFont

    theme = theme or {}
    main = theme.get("main", "#1f2a44")
    soft = theme.get("accent_soft", "#ffd23f")
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font_path = find_font()
    x0, y0, x1, y1 = 60, 1060, 1020, 1330  # 下のキャプションに重ならない位置（左右は真ん中）
    d.rounded_rectangle((x0 + 8, y0 + 12, x1 + 8, y1 + 12), 40, fill=(0, 0, 0, 90))
    d.rounded_rectangle((x0, y0, x1, y1), 40, fill=main, outline=soft, width=8)
    small = ImageFont.truetype(font_path, 50)
    d.text(((x0 + x1) // 2, y0 + 66), lead, font=small, fill="#ffffff", anchor="mm")
    big = _fit_font(d, text, font_path, 78, 44, x1 - x0 - 80)
    d.text(((x0 + x1) // 2, y0 + 172), text, font=big, fill=soft, anchor="mm")
    img.save(out)
    return out


HOOK_SECONDS = 2.0  # 問いと数字を最初から一緒に出す（12/1 本人：数字をあとから出すのは違和感）。最後の0.25秒で表へ溶ける


def still_hook(slide: dict, title: str, theme: dict, out: Path, background: Path | None = None,
               with_number: bool = True) -> Path:
    """1枚まとめの前に出すつかみ画面（12/1 お金で試す）。
    広告や動画づくりの調べ（12/1）から：無地のタイトル画面は「広告っぽい」と思われて飛ばされやすいので、
    後ろに本編の表をぼかして見せ（中身があると分かる）、太い白文字＋黒ふちで大きな数字を出し、少しずつ寄る動きを付ける。
    文字は画面の上から真ん中（下のキャプションと右のボタンに隠れない位置）に置く"""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    font_path = find_font()
    if background and Path(background).exists():
        bg = Image.open(background).convert("RGB").resize((W, H))
        bg = bg.filter(ImageFilter.GaussianBlur(10))
        bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
    else:
        bg = Image.new("RGB", (W, H), theme.get("main", "#1f2a44"))
    d = ImageDraw.Draw(bg)
    soft = theme.get("accent_soft", "#ffd23f")
    parts = []  # (文字, 大きさ, 色)
    if slide.get("kicker"):
        parts.append((_plain(slide["kicker"]), 58, soft))
    parts.append((_plain(slide.get("title") or title), 104, "#ffffff"))
    # 読む文字を減らす（1秒に読めるのは8文字ほど）。問いを先に見せ、答えの数字はあとから出す
    if slide.get("big"):
        parts.append((_plain(slide["big"]).replace("\n", ""), 250, soft if with_number else None))  # 位置をそろえるため、数字の場所は空けておく
    y = 330
    for text, size, color in parts:
        lines = [ln for ln in text.split("\n") if ln.strip()] or [""]
        px = size
        while px > 30:
            font = ImageFont.truetype(font_path, px, index=0)
            if max(d.textlength(ln, font=font) for ln in lines) <= W - 160:
                break
            px -= 4
        lh = int(px * 1.25)
        for ln in lines:
            if color:
                d.text((W // 2, y + lh // 2), ln, font=font, fill=color, anchor="mm",
                       stroke_width=max(4, px // 14), stroke_fill="#000000")
            y += lh
        y += 26
    bg.save(out)
    return out


def make_still_reel(image: Path, out_path: Path, seconds: float = STILL_SECONDS, follow: str = "",
                    theme: dict | None = None, hook: dict | None = None, title: str = "", save: str = "") -> Path:
    """縦長の1枚画像（1080×1920）をBGM付きのリールにする。follow があれば、最後に「フォローすると〇〇」の帯を重ねる。
    save があれば、フォローの帯の直前の1.6秒に「保存して見返してね」の帯を重ねる（accounts/*.json の reel_save。保存はおすすめに乗りやすい）
    hook（1枚目のスライド）があれば、最初の1.5秒に大きな数字のつかみ画面を出してから表に切りかえる（表を見せる時間は変えない）"""
    import numpy as np
    from scipy.io import wavfile

    from .story.bgm import SR, make_bgm

    from . import music

    if hook:
        seconds += HOOK_SECONDS
    if save:
        seconds += FOLLOW_SECONDS  # 表を読む時間を削らないように、保存の帯の分だけ長くする
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bgm = music.bgm_array(Path(image).parent.name, seconds, 1.0, mood="bright")
        if bgm is None:
            bgm = make_bgm(seconds + 0.5)[: int(SR * seconds)] * 0.45
        bgm = bgm[: int(SR * seconds)]
        fade = int(SR * 0.6)
        bgm[-fade:] *= np.linspace(1, 0, fade)[:, None]
        wavfile.write(tmp / "bgm.wav", SR, (np.clip(bgm, -1, 1) * 32767).astype(np.int16))
        base = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
        inputs = ["-loop", "1", "-i", str(image), "-i", str(tmp / "bgm.wav")]
        chain, last, n = [f"[0:v]{base}[b0]"], "b0", 2
        if save:
            follow_banner(save, theme, tmp / "save.png", lead="あとで使えるように")
            inputs += ["-loop", "1", "-i", str(tmp / "save.png")]
            end = max(0.0, seconds - (FOLLOW_SECONDS if follow else 0.0))
            start = max(0.0, end - FOLLOW_SECONDS)
            chain.append(f"[{n}:v]format=rgba[s];[{last}][s]overlay=0:0:enable='between(t,{start:.2f},{end:.2f})'[b0s]")
            last, n = "b0s", n + 1
        if follow:
            follow_banner(follow, theme, tmp / "follow.png")
            inputs += ["-loop", "1", "-i", str(tmp / "follow.png")]
            start = max(0.0, seconds - FOLLOW_SECONDS)
            chain.append(f"[{n}:v]format=rgba[f];[{last}][f]overlay=0:0:enable='gte(t,{start:.2f})'[b1]")
            last, n = "b1", n + 1
        if hook:
            still_hook(hook, title, theme or {}, tmp / "hook.png", background=image)
            inputs += ["-i", str(tmp / "hook.png")]
            frames = int(HOOK_SECONDS * 30)
            # 少しずつ寄る（1.04倍 → 1.0倍）。最後は表へ溶けるように切りかえる
            chain.append(f"[{n}:v]scale=2160:3840,zoompan=z='max(1.04-{0.04 / frames:.5f}*on,1)':d={frames}:"
                         f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setpts=PTS-STARTPTS,"
                         f"format=rgba,fade=t=out:st={HOOK_SECONDS - 0.25:.2f}:d=0.25:alpha=1[h];"
                         f"[{last}][h]overlay=0:0:eof_action=pass[b2]")
            last, n = "b2", n + 1
        if len(chain) > 1:
            vf = ["-filter_complex", ";".join(chain) + f";[{last}]format=yuv420p[v]", "-map", "[v]", "-map", "1:a"]
        else:
            vf = ["-vf", base + ",format=yuv420p"]
        subprocess.run(
            [ffmpeg_exe(), "-y", "-loglevel", "error", *inputs, *vf,
             "-t", str(seconds), "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-shortest", "-movflags", "+faststart", str(out_path)],
            check=True,
        )
    return out_path

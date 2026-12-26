"""「スナックかぶ子」のリールの話。1話＝場面のリスト（つかみ → でも → 手がかり3つ → 答え）。

各場面: html（data-c="n" は n 番目のセリフと同時に出す。data-to は数字が増えていく）、
lines は [(声, 字幕, 話し始めるまでの間)]。字幕は17文字まで。図の数字は説明用の例
"""
import base64
from pathlib import Path

CLAY = Path(__file__).resolve().parents[2] / "assets" / "icons" / "clay"
RED, BLUE, GRAY = "#e8352e", "#2f6fc4", "#8d8a99"
UP, WOW = "a-character-jumping-with-joy", "a-cute-character-with-wide-surprised"
IDEA = "a-character-snapping-fingers-with-a-light-bulb"


def icon(prefix):
    path = sorted(CLAY.glob(prefix + "*.jpg"))[0]
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">'


def dots(n, hot, cold):
    """n個の点。hot 番目までを赤にする。"""
    return f'<div class="dots" data-hot="{hot}">' + "".join(f'<i style="background:{RED if k < hot else cold}"></i>' for k in range(n)) + "</div>"


def bars(*items):
    """棒の図。items: (高さpx, 色, 大きい数字, 説明)"""
    return f'<div class="bars n{len(items)}" data-c="0">' + "".join(
        f'<div><u style="height:{h}px;background:{c}"></u><b>{v}</b><span>{t}</span></div>' for h, c, v, t in items) + "</div>"


def hook(news, mid, big, img, vid, show):
    return {"html": f'<div class="news">{news}</div><div class="mid">{mid}</div>{big}{icon(img)}', "lines": [(vid, show, 0.15)], "sfx": "up"}


def demo(mid, big, img, vid, show):
    return {"html": f'<div class="demo">でも</div><div data-c="0" class="mid">{mid}</div><div data-c="0" class="big blue {"jp" if len(big) > 4 else ""}">{big}</div>{icon(img)}',
            "lines": [(vid, show, 0.15), ("k3", "なんで？", 0.35)], "sfx": "down"}


def clue(no, mid, figure, vid, show, tail=0.9):
    return {"html": f'<div class="tag">手がかり{no}</div><div class="mid">{mid}</div>{figure}', "lines": [(vid, show, 0.2)], "sfx": "pop", "tail": tail}


def answer(mid, figure, vid, show, last="x1", last_show="保存して、次のニュースで", box="📌 保存して、次のニュースで"):
    return {"html": f'<div class="tag y">答え</div><div class="mid">{mid}</div>{figure}<div class="cap box" data-c="1">{box}<br><small>フォローで、株ニュースが毎日わかる</small></div>',
            "lines": [(vid, show, 0.2), (last, last_show, 0.35)], "sfx": "ding", "tail": 1.6}


def mama(show, vid):
    """最後の3秒。すりガラス越しのママが、気になる一言だけ言う（顔は見せない。画像は mama.jpg）。"""
    img = base64.b64encode((Path(__file__).resolve().parent / "mama.jpg").read_bytes()).decode()
    return {"html": f'<div class="mama"><i style="background-image:url(data:image/jpeg;base64,{img})"></i><p data-c="0">{show}</p></div>',
            "lines": [(vid, "", 0.5)], "sfx": "none", "tail": 1.0}


EPISODES = {
    # 日経平均が上がった。でも、わたしの株はマイナス
    "nikkei": [
        hook("今日のニュース", "日経平均", '<div class="big red">+<span data-to="1000">1,000</span><small>円</small></div>', "a-character-jumping-with-confetti", "k1", "日経平均、1,000円高！"),
        demo("わたしの株は", "マイナス", "a-confused-character-with-a-sweat-drop", "k2", "でも、わたしの株はマイナス…"),
        {"html": f'<div class="tag">手がかり①</div><div class="mid">見ているのは<br><b>225社</b>だけ</div>{dots(100, 6, "#d9d5c3")}<div class="cap" data-c="1">上場は約3,700社。<br>赤い分だけ＝約6%</div>',
         "lines": [("k4", "見ているのは、225社だけ", 0.2), ("k5", "上場している会社の、たった6%", 0.3)], "sfx": "pop"},
        {"html": '<div class="tag">手がかり②</div><div class="mid">株価が高い会社ほど<br><b>強く効く</b></div>' + bars((400, RED, "500円", "株価5万円が<br>1%動くと"), (4, GRAY, "5円", "株価500円が<br>1%動くと")),
         "lines": [("k6", "株価が高い会社ほど、強く効く", 0.2), ("k7", "同じ1%でも、大きさが100倍違う", 0.3)], "sfx": "pop"},
        clue("③", "数社が大きく上がると<br><b>全体も上がって見える</b>", dots(100, 30, "#5b8fd6") + '<div class="cap"><em style="color:#e8352e">●</em> 上がった　<em style="color:#5b8fd6">●</em> 下がった<br><small>（イメージ）</small></div>',
             "k8", "全体も、上がって見える", 1.0),
        answer("日経平均は<br><b>「日本の株ぜんぶ」<br>ではない</b>", icon(IDEA), "k9", "日本の株ぜんぶ、ではない", "k10", "保存して、次のニュースで", "次は「TOPIX」も見てみよう"),
        mama("わたしのも、<br>下がってた。", "w1"),
    ],
    # 過去最高の利益。でも、株価は下がった
    "rieki": [
        hook("決算のニュース", "会社の利益が", '<div class="big red jp">過去最高！</div>', "a-character-holding-a-shiny-trophy", "r1", "利益が、過去最高！"),
        demo("株価は", "下がった", "a-character-shrugging-under-a-rain-cloud", "r2", "でも、株価は下がった"),
        clue("①", "発表の<b>前</b>に<br><b>期待で上がっていた</b>", bars((170, "#f3b0ac", "1,000円", "3か月前"), (260, "#ec7a74", "1,200円", "1か月前"), (370, RED, "1,500円", "発表の前日")) + '<div class="cap"><small>（例）</small></div>',
             "r3", "発表の前に、もう上がっていた"),
        clue("②", "みんなの予想に<br><b>届かなかった</b>", bars((300, GRAY, "100億", "去年"), (440, GRAY, "120億", "予想"), (370, RED, "110億", "今年＝最高")) + '<div class="cap"><small>（例）</small></div>',
             "r4", "過去最高でも、予想には届かない"),
        clue("③", "<b>来年の見通し</b>が<br>弱かった", bars((400, RED, "110億円", "今年の利益"), (300, BLUE, "90億円", "来年の見通し")) + '<div class="cap"><small>（例）</small></div>',
             "r5", "来年の見通しが、弱かった"),
        answer("株価が見ているのは<br>今より<b>「これから」</b>", icon("a-character-holding-a-crystal-ball"), "r6", "今より「これから」を見ている"),
        mama("ほめられた次の日って、<br>ちょっとこわいよね。", "w2"),
    ],
    # 50%下がって、50%上がった。でも、元に戻らない
    "modoru": [
        hook("100万円の株が…", '<span style="color:#2f6fc4">50%下がって</span>', '<div class="big red">+50<small>%</small></div>', UP, "m1", "50%下がって、50%上がった！"),
        demo("元に戻らない", "−25万円", WOW, "m2", "でも、25万円足りない…"),
        clue("①", "<b>50%下がる</b>と<br>100万円は半分に", bars((420, GRAY, "100万円", "はじめ"), (210, BLUE, "50万円", "50%ダウン")), "m3", "100万円が、50万円に"),
        clue("②", "50万円の50%は<br><b>25万円だけ</b>", bars((420, GRAY, "100万円", "はじめ"), (210, BLUE, "50万円", "50%ダウン"), (315, RED, "75万円", "50%アップ")), "m4", "50万円の50%は、25万円だけ"),
        clue("③", "元に戻るには<br><b>2倍</b>になる必要がある", '<div class="row"><div>50万円</div>→<div class="y">100万円</div></div><div class="big red" style="font-size:210px;margin-top:30px">+100<small>%</small></div>', "m5", "戻るには、2倍になる必要"),
        answer("大きく下がるほど<br><b>戻るのは大変</b>", "<table><tr><td>下がった</td><td>戻るのに必要</td></tr><tr><td>−10%</td><td>約 +11%</td></tr><tr><td>−30%</td><td>約 +43%</td></tr><tr><td>−50%</td><td>+100%</td></tr></table>",
               "m6", "大きく下がるほど、戻るのは大変"),
    ],
    # 株価が1日で半分。でも、持っている人の損はゼロ
    "bunkatsu": [
        hook("ある朝とつぜん", "株価が1日で", '<div class="big blue" style="font-size:270px">半分！</div>', WOW, "b1", "株価が、1日で半分！"),
        demo("持っている人の損は", "ゼロ", "a-character-shrugging-with-a-question-mark", "b2", "でも、損はゼロ"),
        clue("①", "1株が<b>2株に<br>分けられた</b>", '<div class="row"><div>1株<small>4,000円</small></div>→<div class="y">1株<small>2,000円</small></div><div class="y">1株<small>2,000円</small></div></div>' + icon("a-big-bill-turning-into-several-small-bills"), "b3", "1株が、2株に分けられた"),
        clue("②", "値段は半分、数は2倍<br><b>合計は同じ</b>", "<table><tr><td>前</td><td>あと</td></tr><tr><td>4,000円</td><td>2,000円</td></tr><tr><td>× 1株</td><td>× 2株</td></tr><tr><td>4,000円</td><td>4,000円</td></tr></table>", "b4", "値段は半分、数は2倍"),
        clue("③", "会社のねらいは<br><b>買いやすくする</b>こと", bars((420, GRAY, "40万円", "分ける前"), (210, RED, "20万円", "分けたあと")) + '<div class="cap"><small>（100株買うときの例）</small></div>', "b5", "ねらいは、買いやすくすること"),
        answer("ケーキを切り分けただけ<br>これが<b>「株式分割」</b>", icon(IDEA), "b6", "切り分けただけ＝株式分割"),
    ],
    # いますぐ売りたい。でも、売れない
    "stopyasu": [
        hook("悪いニュースが出た！", "この株、いますぐ", '<div class="big blue jp">売りたい！</div>', "a-character-sweating-with-a-speech-bubble", "s1", "この株、いますぐ売りたい！"),
        demo("ボタンを押しても", "売れない", "a-confused-character-with-a-sweat-drop", "s2", "でも、売れない"),
        clue("①", "1日に下がっていい幅は<br><b>決まっている</b>", bars((420, GRAY, "1,000円", "きのうの終わり"), (294, BLUE, "700円", "きょうの下限")) + '<div class="cap"><small>（1,000円なら300円まで）</small></div>', "s3", "下がっていい幅は、決まっている"),
        clue("②", "みんなが売りたくて<br><b>買う人がいない</b>", dots(100, 3, "#5b8fd6") + '<div class="cap"><em style="color:#5b8fd6">●</em> 売りたい人　<em style="color:#e8352e">●</em> 買いたい人<br><small>（イメージ）</small></div>', "s4", "売りたい人だらけ、買う人がいない"),
        clue("③", "売れ残ったまま<br><b>その日が終わる</b>ことも", '<div class="row"><div>15:30<small>取引おわり</small></div>→<div class="off">まだ<small>売れてない</small></div></div>' + icon("a-line-of-cute-characters-waiting"), "s5", "売れ残ったまま、終わることも"),
        answer("これが<b>「ストップ安」</b><br>買う人がいて<br>はじめて売れる", icon(IDEA), "s6", "買う人がいて、はじめて売れる"),
        mama("離れたいのに、<br>離れられない。<br>……株の話ね。", "w3"),
    ],
    # 20万円もうかった。でも、受け取りは約16万円
    "zeikin": [
        hook("株を売ったら", "もうけが", '<div class="big red">+<span data-to="20">20</span><small>万円</small></div>', UP, "z1", "株で、20万円もうかった！"),
        demo("受け取りは", "約16万円", WOW, "z2", "でも、受け取りは約16万円"),
        clue("①", "もうけから約20%の<br><b>税金</b>が引かれる", '<div class="stack"><div style="height:480px;font-size:76px">手元に残る<br>約15万9千円</div><div style="height:140px;background:#2f6fc4;color:#fff">税金 約4万1千円</div></div><div class="cap"><small>（税率 20.315%）</small></div>', "z3", "もうけから、約20%の税金"),
        clue("②", "税金がかかるのは<br><b>もうけの分だけ</b>", '<div class="stack"><div style="height:140px;background:#e8352e;color:#fff">もうけ 20万円 ← 税金</div><div style="height:480px;font-size:76px">元のお金 100万円<br>税金なし</div></div>', "z4", "かかるのは、もうけの分だけ"),
        clue("③", "自動で引かれる口座だと<br><b>気づきにくい</b>", icon("a-payslip-with-scissors-cutting-it") + '<div class="cap">「特定口座・源泉徴収あり」なら<br>売ったときに自動で引かれる</div>', "z5", "自動で引かれると気づきにくい"),
        answer("もうけは<b>8割</b>で考える", '<div class="row"><div>ふつうの口座<small>20万円 → 約16万円</small></div></div><div class="row" style="margin-top:24px"><div class="y">NISA<small>20万円 → 20万円</small></div></div><div style="height:30px"></div>', "z6", "NISAなら、この税金はゼロ"),
        mama("4万円あったら、<br>なに食べたい？", "w4"),
    ],
    # 配当をもらえる権利。でも次の日、株価が下がった
    "haito": [
        hook("この日に持っていれば", "配当の権利", '<div class="big red jp">ゲット！</div>', "a-happy-character-hugging-a-present", "h1", "配当をもらえる権利、ゲット！"),
        demo("次の日、株価が", "下がった", "a-character-shrugging-under-a-rain-cloud", "h2", "でも次の日、株価が下がった"),
        clue("①", "配当をもらえる人は<br><b>前の日で締め切り</b>", icon("a-calendar-with-a-circled-date") + '<div class="cap">この日を<br>「権利付き最終日」という</div>', "h3", "配当は、前の日で締め切り"),
        clue("②", "きょう買っても<br><b>今回の配当はなし</b>", '<div class="row"><div class="y">きのう買った<small>配当 もらえる</small></div></div><div class="row" style="margin-top:36px"><div class="off">きょう買った<small>今回の配当 もらえない</small></div></div>', "h4", "きょう買っても、もらえない"),
        clue("③", "だから<b>配当の分だけ</b><br>安くなりやすい", bars((400, GRAY, "1,000円", "きのう<br>（配当20円つき）"), (380, BLUE, "980円", "きょう<br>（配当なし）")) + '<div class="cap"><small>（例。実際はほかの理由でも動く）</small></div>', "h5", "配当の分だけ、安くなりやすい"),
        answer("配当はおまけではなく<br><b>会社のお金</b>から出る", icon(IDEA), "h6", "配当は、会社のお金から出る"),
    ],
}

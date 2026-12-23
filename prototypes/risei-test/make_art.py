"""恋愛の選ぶ・診断型アカウント（準備中）の試作の絵を作る。GitHub Actions で動かす。

絵は大人（30歳前後）・ふつうの服・肌を見せない。ドキッとさせるのは言葉と場面で、絵は恋愛漫画の範囲にとどめる。
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

STYLE = ("elegant modern romance webtoon illustration for adults, clean fine lines, soft cinematic night lighting in deep "
         "wine red, navy and warm gold, tasteful and wholesome")
CAST = ("a Japanese man aged about 32 with short black hair, dark navy coat and white shirt; "
        "a Japanese woman aged about 30 with shoulder-length dark brown hair, beige coat and wine-red knit sweater. "
        "Both are clearly mature adults and fully clothed in winter outfits")
GRID = ("A page laid out as a strict grid of 2 columns and 3 rows: exactly 6 equal rectangular panels, each wider than tall "
        "(3:2), separated by plain white gutters of equal width. Style for every panel: " + STYLE + ". No speech bubbles. "
        "Do not depict any real person or brand. Same two characters in every panel: " + CAST + ".\n")


def panels(items):
    return GRID + "\n".join(f"Panel {i}: {d}." for i, d in enumerate(items, 1))


OUTFIT = ("A page laid out as a strict grid of 3 columns and 2 rows: exactly 6 equal rectangular panels, each taller than wide "
          "(2:3), separated by plain white gutters of equal width. Style for every panel: " + STYLE + ", fashion lookbook, "
          "one full-body standing figure from head to shoes, small in the frame with space above the head. No speech bubbles. "
          "Do not depict any real person or brand. The person is a clearly mature adult in modest, non-revealing clothes, "
          "natural relaxed pose. ")

JOBS = {
    "fuku-josei": ("1:1", "2K", OUTFIT + "The same Japanese woman aged about 30 with shoulder-length dark brown hair:\n" + "\n".join([
        "Panel 1: a loose cream knit sweater and a long skirt, hands hidden in the sleeves.",
        "Panel 2: an elegant long-sleeved, high-necked, ankle-length black dress at a restaurant entrance.",
        "Panel 3: a smart grey pantsuit and glasses, holding a folder.",
        "Panel 4: an oversized hoodie and wide sweatpants, holding a mug.",
        "Panel 5: a full-body fluffy green dinosaur costume, proud pose, comical.",
        "Panel 6: no person at all: a clothing-shop fitting room with its heavy red curtain completely closed, a spotlight on it.",
    ])),
    "fuku-dansei": ("1:1", "2K", OUTFIT + "The same Japanese man aged about 32 with short black hair:\n" + "\n".join([
        "Panel 1: a white shirt with sleeves rolled to the elbow and dark trousers.",
        "Panel 2: a black turtleneck and a long coat.",
        "Panel 3: a sharp navy three-piece suit, adjusting his cuff.",
        "Panel 4: a knit sweater and an apron in a kitchen, holding a frying pan.",
        "Panel 5: a full suit of samurai armour on a city street, proud pose, comical.",
        "Panel 6: a T-shirt and knee-length shorts in heavy falling snow, shivering with a brave smile, comical.",
    ])),
    "shuden": ("1:1", "2K", panels([
        "at a quiet station gate at night, the man looks at her earnestly, hands in his coat pockets",
        "the two walk side by side along a street lit by lamps, taking the long way home",
        "the two sit across a table in an all-night cafe with coffee, laughing",
        "the man holds out his scarf to her in the cold night air, breath visible",
        "close-up of the man glancing back over his shoulder with a slightly lonely expression, city lights behind",
        "close-up of a hand lightly holding the sleeve of the other person's coat",
    ])),
    "shigusa": ("1:1", "2K", panels([
        "the man in a shirt loosening his necktie after work, looking away",
        "the man rolling up his shirt sleeve to the elbow at a desk",
        "the man driving at night with both eyes on the road, one hand on the wheel, city lights outside",
        "the man taking off his glasses at a desk, tired soft smile",
        "the man resting his chin on his hand at a cafe table, listening and smiling at the viewer",
        "the man offering his coat to the woman on a chilly street",
    ])),
    # 実名の香水を出す回。本物と見まちがえる瓶を描かないよう、瓶は出さず香りの素材だけにする
    "kaori-sozai": ("3:2", "2K",
                    GRID.split(" Style for every panel")[0].replace("2 columns and 3 rows", "3 columns and 2 rows")
                    .replace("each wider than tall (3:2)", "each square")
                    + " Moody close-up still life photographs, dark wine-red background, warm golden side light, rich and "
                    "luxurious. No bottles, no perfume, no packaging, no people.\n" + "\n".join([
                        "Panel 1: a creamy white bar of soap with glistening soap bubbles.",
                        "Panel 2: soft white cotton flowers on folded white knit fabric.",
                        "Panel 3: sandalwood sticks and shavings with a thin wisp of smoke.",
                        "Panel 4: vanilla pods and a vanilla flower.",
                        "Panel 5: fresh figs cut open with green fig leaves.",
                        "Panel 6: a deep dark-red velvet rose."])),
    "kyori": ("3:2", "2K",
              "Two people standing far apart in strict side profile facing each other on a plain pure white background: on "
              "the far left " + CAST.split(";")[0] + ", facing right; on the far right a Japanese woman aged about 30 with "
              "shoulder-length dark brown hair and a wine-red knit sweater, facing left. Both shown from the waist up, same "
              "scale, arms at their sides, calm shy expressions, wide empty white space between them, nothing else. "
              "Elegant modern romance webtoon illustration, clean fine lines, clearly mature adults, fully clothed."),
}

for name, (aspect, size, prompt) in JOBS.items():
    out = HERE / "art" / f"{name}.jpg"
    if not out.exists():
        imagegen.generate(prompt, out, aspect=aspect, size=size, kind="comic", models=["gemini-nano-banana-2.1"])

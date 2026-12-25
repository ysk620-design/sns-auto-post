"""「スナックかぶ子」のアイコン案を Gemini で作る。icon/<案>.jpg に保存する（ある絵は作らない）。

ママは架空の人物。実在の人に似せない。はっきり大人に見える見た目にし、肌の露出や性的な見せ方はしない。
写真らしさは、短い指示で「スマホで撮った普段の1枚」と頼むのがいちばん自然になる
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

PHOTO = "A real everyday photo taken on a phone at night in Japan, square. The main subject is large and centered and reads clearly even as a tiny round profile picture. "
SIGN = "The only text in the picture is the Japanese word 「かぶ子」 in bold brush lettering, written correctly and very large. No other text, no logos. "
SHADOW = (
    "A close-up of a glowing yellow light-box sign of a small old Japanese snack bar at night; the glowing yellow panel fills almost the whole picture, dark alley only at the corners. "
    "A real, crisp black shadow falls on the panel: the profile of an elegant woman, hair in a loose bun with a hairpin, long neck, clear nose, lips and chin. "
)
DESIGNS = {
    "g-shadow-right": SHADOW + "The shadow profile is large on the right side, facing left. On the left side, written vertically in big black letters, the name. " + SIGN,
    "h-shadow-left": SHADOW + "The shadow profile is large on the left side, facing right toward the name, which is written vertically in big black letters on the right side. " + SIGN,
    "i-window": "The glowing yellow frosted-glass window of a small snack bar at night, filling almost the whole picture. Behind the glass stands an elegant woman, seen only as a crisp black silhouette in profile, "
                "hair in a loose bun with a hairpin, raising a whisky glass. Painted on the glass beside her in big black letters, vertical, the name. " + SIGN,
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(6) as ex:
        done = list(ex.map(lambda x: imagegen.generate(PHOTO + x[1], HERE / "icon" / f"{x[0]}.jpg", size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

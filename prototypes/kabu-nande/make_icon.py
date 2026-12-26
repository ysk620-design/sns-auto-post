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

PHOTO = "A real everyday photo taken on a phone at night in Japan. The main subject is large and centered and reads clearly even as a tiny round profile picture. "
SIGN = "The only text in the picture is the Japanese word 「かぶ子」 in bold brush lettering, written correctly and very large. No other text, no logos. "
GLASS = (
    "Seen from a dark alley at night: the amber-lit frosted glass of a small Japanese snack bar. Behind the glass, a real elegant woman in a turtleneck, hair in a loose bun, "
    "seen only as a soft, slightly blurred natural shadow, the way a person really looks through frosted glass, not a paper cut-out. No text anywhere. "
)
DESIGNS = {
    "j-icon": GLASS + "Her head and shoulders in profile fill about seventy percent of the picture. ",
    "k-icon": GLASS + "Her head and shoulders in profile fill about seventy percent of the picture, chin resting on one hand, a hint of dark hair colour and red lips just visible through the glass. ",
}
SCENES = {
    "m-end": GLASS + "Tall vertical picture: the glass door fills the frame, she stands behind it in the lower half, one hand resting on the glass, the upper part is plain glowing glass with empty space. ",
}


def main() -> int:
    jobs = {k: (v, "1:1") for k, v in DESIGNS.items()} | {k: (v, "9:16") for k, v in SCENES.items()}
    todo = {k: v for k, v in jobs.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(6) as ex:
        done = list(ex.map(lambda x: imagegen.generate(PHOTO + x[1][0], HERE / "icon" / f"{x[0]}.jpg", aspect=x[1][1], size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

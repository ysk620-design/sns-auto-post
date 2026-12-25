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
DESIGNS = {
    "a-sign": "A glowing yellow plastic light-box sign of a small old Japanese snack bar, standing in a dark narrow alley on wet asphalt. Black letters on yellow. " + SIGN,
    "b-neon": "A warm pink and yellow neon sign on a dark wooden wall of a small Japanese snack bar. " + SIGN,
    "c-back": "Seen from behind: an elegant woman aged 32 in a black turtleneck, dark hair in a loose bun with a gold hairpin, nape and one small gold earring visible, face not visible, "
              "standing in a dim bar in front of glowing yellow shelves of whisky bottles. No text. ",
    "d-door": "A woman aged 32 in a black turtleneck peeks out from behind the half-open wooden door of a small snack bar, warm yellow light spilling into the dark alley. "
              "Only her long dark hair, one eye and her fingers on the door edge are visible, inviting and playful. No text. ",
    "e-glass": "Behind a dark bar counter a woman aged 32 in a black turtleneck holds up a whisky glass in front of her face, the amber glass with a big round ice ball hides her eyes, "
               "below it her glossy red lips smile, mouth closed. Yellow light from behind. No text. ",
    "f-paper": "Behind a dark bar counter a woman aged 32 in a black turtleneck hides the lower half of her face behind a folded newspaper, only her smiling eyes, thin bangs and dark hair show above it. "
               "The newspaper print is blurry and unreadable. Warm yellow bar light. She is fictional and does not resemble any real person. ",
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(6) as ex:
        done = list(ex.map(lambda x: imagegen.generate(PHOTO + x[1], HERE / "icon" / f"{x[0]}.jpg", size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

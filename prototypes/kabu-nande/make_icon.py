"""「スナックかぶ子」のアイコン案（口元だけの写真風）を Gemini で作る。icon/<案>.jpg に保存する（ある絵は作らない）。

ママは架空の人物。実在の人に似せない。上品な広告写真の雰囲気にし、肌の露出や性的な見せ方はしない
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

BASE = (
    "Photorealistic beauty-brand advertising photograph, square profile picture. A fictional, entirely invented cute and stylish Japanese "
    "woman, clearly an adult aged 28, charming like the popular older sister everyone adores. Tight crop on the lower half of her face: "
    "the top edge of the picture cuts across the middle of the nose, her eyes are never shown, so her identity stays a mystery. "
    "The mouth is in the exact center of the picture and wide enough to read instantly in a tiny circle. Soft rounded cheeks, slim youthful "
    "jawline, dewy luminous skin with a very light natural blush, fresh and healthy. Completely clear skin: no moles, no beauty marks, no freckles, no "
    "wrinkles, no smile lines. Full neat lips, natural proportions. Tasteful and wholesome, fully covered neckline. Bright flattering "
    "soft beauty-dish light, clean airy colors, 85mm lens, high-end Japanese cosmetics campaign look. "
)
DESIGNS = {
    "a-smile": "Glossy coral-red lips in a bright friendly closed smile with lifted corners, brown bob hair framing the cheeks, plain sunny yellow backdrop (#ffc800), black turtleneck.",
    "b-turnip": "Glossy cherry-red lips, playful smile. She holds one small fresh white Japanese turnip with green leaves right beside her cheek with her fingertips, sunny yellow backdrop, black turtleneck.",
    "c-secret": "Glossy rose-red lips, playful smile, one index finger lightly held upright just beside the lips in a cute 'secret' gesture without covering the mouth, short glossy pink nails, warm peach backdrop, cream knit turtleneck.",
    "d-grin": "Glossy red lips in a happy open smile showing neat white teeth, light brown wavy hair touching the cheeks, sunny yellow backdrop, black turtleneck.",
    "e-bar": "Glossy cherry-red lips, gentle smile, dark brown hair, she holds a glass of golden ginger ale with a slice of lemon near her cheek, pretty bokeh of warm bar lights, black turtleneck.",
    "f-turnip-lips": "Glossy cherry-red lips, cheeky closed smile. A tiny white Japanese turnip with green leaves hangs as an earring beside her jaw, dark brown hair tucked behind the ear, sunny yellow backdrop, black turtleneck.",
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(lambda x: imagegen.generate(BASE + x[1], HERE / "icon" / f"{x[0]}.jpg", size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

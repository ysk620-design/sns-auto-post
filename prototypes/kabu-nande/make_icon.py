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
    "Photorealistic high-end perfume and lipstick campaign photograph, square profile picture, dark and moody. A fictional, entirely "
    "invented beautiful and cute Japanese woman, clearly an adult aged 28, the mysterious young owner of a small Tokyo snack bar at night. "
    "Tight crop on the lower half of her face: the top edge of the picture cuts across the middle of the nose, her eyes are never shown. "
    "The mouth is close to the center of the picture and wide enough to read instantly in a tiny circle. Low-key film-noir lighting: most of the "
    "picture falls into deep black shadow, one soft warm key light sculpts the lips, the cheek and the jawline, so the glossy lips glow out of the dark. "
    "Slim youthful jawline, smooth luminous skin. Completely clear skin: no moles, no beauty marks, no freckles, no wrinkles, no smile lines. "
    "Lips closed in a quiet, confident, slightly teasing smile, natural proportions. Elegant and dignified, black high-neck top, nothing revealing. "
    "85mm lens, shallow depth of field, rich contrast, subtle film grain. "
)
EARRING = "A tiny white Japanese turnip with green leaves hangs as an earring beside her jaw, catching the light clearly. "
DESIGNS = {
    "a-noir-earring": "Deep red glossy lips, glossy black hair tucked behind the ear. " + EARRING + "Pure black background.",
    "b-amber-bar": "Deep red glossy lips, dark brown hair. " + EARRING + "Behind her a dim bar with a few small amber lights far out of focus.",
    "c-neon": "Deep red glossy lips, black bob hair. Thin magenta neon rim light on one side and warm amber light on the other, black background, Tokyo night-street mood. " + EARRING,
    "d-half": "Deep wine-red glossy lips. Dramatic side light: exactly one half of the face is lit, the other half melts into black. " + EARRING,
    "e-secret": "Deep red glossy lips, one slender index finger held upright just beside the lips, wine-red nails, without covering the mouth. Black background, warm side light.",
    "f-whisky": "Deep red glossy lips, she holds a crystal whisky glass near her cheek, its amber glow lights her jaw and lips. Dark bar. " + EARRING,
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(lambda x: imagegen.generate(BASE + x[1], HERE / "icon" / f"{x[0]}.jpg", size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

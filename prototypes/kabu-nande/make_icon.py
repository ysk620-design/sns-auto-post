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
    "Photorealistic luxury cosmetics advertising photograph, square profile picture. A fictional, entirely invented elegant Japanese "
    "woman in her early forties, the witty owner of a small old-school Tokyo snack bar. The frame is cropped so that only the lower half "
    "of her face is visible: the top edge of the picture cuts just above the tip of the nose, her eyes are never shown, so her identity "
    "stays a mystery. Lips closed in a calm, knowing, slightly mischievous smile, flawless classic red lipstick with a satin finish, "
    "a tiny beauty mark just below the left corner of the mouth. Realistic skin texture with fine pores, natural proportions. "
    "Tasteful and dignified, fully covered neckline. The lips are the brightest, sharpest point and sit in the exact center, large enough "
    "to read instantly as a 40-pixel circle. Shot on an 85mm lens, shallow depth of field, cinematic lighting. "
)
DESIGNS = {
    "1-gold": "Black high-collar kimono. Plain rich golden yellow studio backdrop (#ffc800), crisp soft-box light, bold two-color look: yellow and black with red lips.",
    "2-bar": "Black high-collar kimono. Dark intimate bar at night behind her, warm amber bokeh lights, golden rim light along the jaw.",
    "3-newspaper": "She holds a folded Japanese-style newspaper just below her chin with black lace-free satin gloves, golden yellow backdrop.",
    "4-glass": "She holds a small whisky glass with amber light close to her chin, dark background with golden glow.",
    "5-finger": "She holds one index finger upright in front of her lips in a 'it is a secret' gesture, dark red manicure, deep black background with golden side light.",
    "6-turnip": "She holds a small fresh white Japanese turnip with green leaves next to her chin, playful and stylish, golden yellow backdrop, black high-collar kimono.",
}


def main() -> int:
    todo = {k: v for k, v in DESIGNS.items() if not (HERE / "icon" / f"{k}.jpg").exists()}
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(lambda x: imagegen.generate(BASE + x[1], HERE / "icon" / f"{x[0]}.jpg", size="2K",
                                                       models=["gemini-3-pro-image", "gemini-nano-banana-2.1"]), todo.items()))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

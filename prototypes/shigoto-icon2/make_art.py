"""シゴトの差のアイコン試作・2回目（投稿には使わない）。"""
import glob
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from autopost import imagegen as g  # noqa: E402

OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
JOBS = {
    "1": "Candid smartphone flash photo of a real white cockatoo wearing a crisp white shirt collar and a slim black necktie, staring straight into the camera with one sharp dark eye, head slightly tilted, beak slightly open as if about to speak. Tight centered head-and-chest framing filling about 75 percent of the frame, deep burgundy wall falling into shadow, harsh direct flash, natural feather texture, slight grain, realistic amateur snapshot, deadpan mood, uncluttered square composition, no text",
    "2": "Realistic low-light smartphone photo, close-up of an adult office worker's torso in a black suit and buttoned dark shirt, one hand pulling the jacket open. A single large folded blank paper in the inner pocket glows intense cold mint green, lighting the fingers and lining. Face out of frame, nearly black surroundings, one large bright shape at center, mysterious mood, real fabric texture, subtle grain, square composition, no text",
    "3": "Real photograph of one vintage wind-up chattering teeth toy, oversized white plastic teeth and glossy red gums, mouth wide open mid-chatter, small metal key on the side, standing alone on a saturated cobalt blue desk against a cobalt blue wall. Close-up filling most of the frame, hard side light, strong shadow, tiny scratches and worn plastic, handmade practical object, absurd deadpan humor, square composition, no text",
    "5": "Authentic-looking medical X-ray film of an adult human head in side profile, translucent pale blue-gray skull on pure black, jaw slightly open. Held between the teeth is one large folded rectangular paper note, glowing solid bright white, clearly the brightest and sharpest shape, wider than half the face. Head cropped tightly around jaw and mouth, soft film grain, slight exposure unevenness, eerie yet witty, simple high-contrast silhouette, square composition, no text",
}
for w in ("Black", "Bold"):
    fonts = glob.glob(f"/usr/share/fonts/**/NotoSerifCJK-{w}.ttc", recursive=True)
    if fonts:
        im = Image.new("RGB", (1024, 1024), "#FF2E88")
        d = ImageDraw.Draw(im)
        d.text((455, 500), "あ", font=ImageFont.truetype(fonts[0], 700, index=0), fill="#0A0A0A", anchor="mm")
        big = Image.new("L", (1400, 1400))
        ImageDraw.Draw(big).text((100, 100), "、", font=ImageFont.truetype(fonts[0], 1000, index=0), fill=255)
        t = big.crop(big.getbbox())
        t = t.resize((170, int(170 * t.height / t.width)))
        im.paste("#0A0A0A", (745, 640), t)
        im.save(OUT / "4.jpg", quality=95)
        break


def one(name):
    if not (OUT / f"{name}.jpg").exists():
        g.generate(JOBS[name], OUT / f"{name}.jpg", models=["gemini-nano-banana-2.1", "gemini-3.1-flash-image"])


with ThreadPoolExecutor(4) as ex:
    list(ex.map(one, JOBS))

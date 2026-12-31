"""シゴトの差のアイコン試作（投稿には使わない）。"""
import base64
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from autopost import imagegen as g  # noqa: E402

HERE = Path(__file__).parent
REF = base64.b64encode((HERE / "ref.jpg").read_bytes()).decode()
P1 = ("Square flat vector icon of the same friendly young Japanese office worker as the reference: short black hair with bangs, navy suit #14213d, white shirt, navy tie, warm smile. Close-up, very large head, holding one big blank yellow cue card #ffd23f directly under his chin with both hands. The card covers most of his chest. Solid orange background #ff6b35, thick navy outlines, simple shapes, high contrast. Everything centered inside a circular safe area with generous margins, no text.")
P2 = ("Square flat vector icon of the same young Japanese office worker as the reference, short black hair with bangs, peeking playfully over a huge blank yellow cue card #ffd23f. Only his hair, raised eyebrows and big friendly eyes glancing sideways are visible above the card, which fills the lower half. Small fingertips grip the top edge. Solid orange background #ff6b35, bold navy #14213d outlines, minimal detail, cheerful and not sneaky. Centered inside a circular safe area with generous margins, no text.")
JOBS = {
    "1a": (P1, True), "2a": (P2, True), "2b": (P2, True),
    "3a": ("Square flat vector icon, extreme close-up of one suit breast pocket, no person visible. The entire background is solid navy #14213d, like suit fabric. One oversized yellow memo card #ffd23f with a folded corner and three thick navy lines sticks up out of a simple wide pocket, which is drawn with a bold orange #ff6b35 top band. Card is tall, slightly tilted and fills the center. Thick clean shapes, high contrast, no texture. Centered inside a circular safe area, no text.", False),
    "4a": ("Square flat vector icon of one single object: a large rounded speech bubble that is also a paper memo card. Bright yellow #ffd23f shape with a chunky tail at the bottom left and a folded paper corner at the top right. Inside it are three very thick horizontal navy #14213d bars of different lengths, suggesting written lines. Solid orange background #ff6b35, bold navy outline, geometric and original, not resembling any existing app logo. Centered inside a circular safe area with generous margins, no text.", False),
    "5a": ("Square flat vector icon of one large blank yellow cue card #ffd23f, a wide rounded rectangle, held up from below by two simple cartoon hands with short navy #14213d suit sleeves and white cuffs. No face or body visible. The card fills most of the image and its surface is completely empty and flat, leaving clean space for lettering added later. Solid navy background slightly lighter than the sleeves, thick orange #ff6b35 card outline. Centered inside a circular safe area with generous margins, no text.", False),
    "6a": ("Square flat vector icon of one original mascot: a chubby yellow memo card #ffd23f with rounded corners and one folded top corner, wearing a short wide orange #ff6b35 necktie. It has two large oval navy eyes, one winking, and a small confident smile. No arms, no legs, no extra props. Solid navy background #14213d, thick simple shapes, very high contrast, friendly for young adult office workers rather than children. Centered large inside a circular safe area with generous margins, no text.", False),
}


def one(name):
    out = HERE / "out" / f"{name}.jpg"
    if out.exists():
        return
    prompt, ref = JOBS[name]
    parts = [{"text": prompt + " Fill the whole square with the background color, no circle frame, no border."}]
    if ref:
        parts.insert(0, {"inlineData": {"mimeType": "image/jpeg", "data": REF}})
    for model in ("gemini-nano-banana-2.1", "gemini-3.1-flash-image"):
        status, res = g._post(f"{g.API}/models/{model}:generateContent", {
            "contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1", "imageSize": "1K"}},
        }, g.api_key())
        img = g._find_image(res) if status == 200 else None
        print(name, model, status, "ok" if img else g._error_text(res))
        if img:
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(img)
            return


with ThreadPoolExecutor(4) as ex:
    list(ex.map(one, JOBS))

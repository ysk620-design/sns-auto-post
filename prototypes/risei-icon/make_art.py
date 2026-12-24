"""理性テストのアイコン案の絵を作る（試作。main には入れない）。"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from autopost import imagegen  # noqa: E402

BASE = ("Square social-media profile icon that will be cropped to a circle and shown very small. One single bold subject, "
        "centred, filling about 75% of the frame, strong contrast, simple readable silhouette, uncluttered dark wine-red "
        "to near-black background filling the whole square, palette limited to wine red, coral pink, cream and gold. "
        "No text, no letters, no logo, no border, no circle frame. Tasteful. Do not depict any real person. ")
COMIC = "Elegant modern romance webtoon style, crisp clean lines, dramatic warm rim light. "
GLOSS = "Polished premium 3D illustration, soft studio light, glossy highlights. "
FLAT = "Minimal flat vector emblem with refined shapes, high-end brand mark quality. "

JOBS = {
    "me": COMIC + "Tight close-up of the face of a clearly adult Japanese woman aged about 30 covering her face with one hand, "
          "one eye peeking out between her spread fingers, blushing, curious and amused, as if she should not look but cannot resist.",
    "shii": COMIC + "Tight close-up of the face of a clearly adult Japanese woman aged about 30 with shoulder-length dark brown hair "
            "and a high-necked knit, index finger raised in front of her closed smiling lips in a 'keep it secret' gesture, "
            "knowing sideways glance.",
    "ito": GLOSS + "A single thick red thread stretched diagonally and tightly, frayed in the middle and about to snap, held "
           "by just one last glowing golden strand, tiny fibres and sparks flying.",
    "kagi": GLOSS + "A coral-red heart-shaped padlock with a gold shackle that has just popped open, warm golden light "
            "leaking from its keyhole.",
    "futari": FLAT + "Two adult face profiles, a man on the left in cream and a woman on the right in coral pink, facing each "
              "other very close without touching, the dark gap between their profiles glowing gold.",
    "ringo": GLOSS + "A deep red glossy apple with one bite taken out of it, the bite mark shaped like a heart, gold stem and "
             "a gold leaf.",
}


def run(job):
    name, prompt = job
    out = HERE / "art" / f"{name}.jpg"
    if not out.exists():
        imagegen.generate(BASE + prompt, out, aspect="1:1", size="1K", kind="comic", models=["gemini-nano-banana-2.1"])


with ThreadPoolExecutor(3) as ex:
    list(ex.map(run, JOBS.items()))

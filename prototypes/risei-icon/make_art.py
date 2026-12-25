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


END = " Everything important inside the central circle, strong contrast, readable when tiny. No text, no logo. Does not resemble any real person."
EYE = ("Square candid photo snapped on a smartphone by a friend at the next seat in a dark bar. Tight close-up of a fictional "
       "Japanese {who} in their late twenties, clearly adult, in a dark wine-red turtleneck, covering the face with one hand, two fingers parted wide "
       "so one bright eye peeks through, {mood}. Soft light on the face, dark background, natural skin, no rings.")
PHOTO = {
    "p-me1": EYE.format(who="woman", mood="amused, a smile in the eye") + END,
    "p-me2": EYE.format(who="woman", mood="embarrassed but unable to look away; the eye is exactly centred and very large in the frame") + END,
    "p-me3": EYE.format(who="man", mood="embarrassed and amused") + END,
    "p-sode": "Square realistic smartphone photo at night, extreme close-up of one adult hand gripping the sleeve of another person's black wool "
              "coat, as if to say don't go yet. The hand wears a deep crimson knit cuff, short plain nails, no rings. No faces. One warm "
              "streetlight from the side, dark blurred background. Hand large, filling 65% of the frame." + END,
    "p-hi": "Square realistic photograph, one short deep-red candle with a single large flame bending sharply sideways, as if about to be "
            "blown out, thin smoke trail. Plain near-black burgundy background. Candle and flame centred, filling 75% of the frame." + END,
}

EYE2 = ("Square candid photo snapped on a smartphone by a friend at the next seat in a dim bar. Very tight close-up of a fictional Japanese woman "
        "in her late twenties, clearly adult, soft dry dark hair, dark wine-red turtleneck visible at the bottom. She {pose}. "
        "Neutral whitish light on her face, plain very dark wine-red background, natural skin, no rings." + END)
PHOTO |= {
    "q1": EYE2.format(pose="hides her face behind one open hand, relaxed natural fingers with the thumb by her cheek, and one smiling eye looks at "
                           "the camera through the gap between index and middle finger, that eye in the centre of the picture"),
    "q2": EYE2.format(pose="covers her face with both hands, laughing, and peeks at the camera with one eye through a gap in her fingers, that eye in "
                           "the centre of the picture"),
    "q3": EYE2.format(pose="rests one hand over half of her face, covering one eye, thumb on her cheek; the other eye looks at the camera with a "
                           "mischievous half smile"),
    "q-comic": BASE + COMIC + "Very tight close-up of a clearly adult Japanese woman aged about 30 in a wine-red turtleneck that covers her whole "
               "neck, hair down. She hides her face behind one open hand with relaxed natural fingers, no rings, and one large curious eye, in the "
               "centre of the picture, peeks through the gap, blushing with a mischievous smile.",
}


def run(job):
    name, prompt = job
    out = HERE / "art" / f"{name}.jpg"
    if not out.exists():
        imagegen.generate((prompt if name in PHOTO else BASE + prompt), out, aspect="1:1", size="1K", kind="comic", models=["gemini-nano-banana-2.1"])


with ThreadPoolExecutor(3) as ex:
    list(ex.map(run, [*JOBS.items(), *PHOTO.items()]))

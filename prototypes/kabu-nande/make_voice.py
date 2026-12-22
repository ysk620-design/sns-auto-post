"""試作「株のなんで？」のセリフを、言いかえ育児の試作と同じ仕組み（Gemini の読み上げ）で作る。"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("drama_voice", HERE.parent / "iikae-drama" / "make_voice.py")
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
voice.HERE, voice.OUT = HERE, HERE / "voice"

if __name__ == "__main__":
    sys.exit(voice.main())

# 声は voice/cast.json で指定した、用意された声を使う

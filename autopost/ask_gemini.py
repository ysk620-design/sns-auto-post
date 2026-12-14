"""リポジトリの文書（数字の集め方の決まりなど）を Gemini に読んでもらい、意見をプルリクエストにコメントする。

使い方（GitHub Actions の ask-gemini.yml から）:
  python -m autopost.ask_gemini docs/metrics.md > /tmp/answer.md
GEMINI_API_KEY が必要。文書には数字や個人情報を書かない（公開リポジトリのため、そのまま送る）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from .review import MODELS, _call

PROMPT = """あなたはSNSマーケティングとデータ分析の専門家です。
次の文書は、Instagramの小さなアカウント（フォロワー数百人まで）を複数運用しているチームの「数字の集め方と計算の決まり」です。
Instagram Graph API（insights）の仕様もふまえて、次の観点で厳しく点検してください。

1. 定義が論理的に正しいか（分母と分子の期間・単位がそろっているか、二重に数えていないか）
2. 見落としている例外処理（API の仕様・データの遅れ・欠損・削除された投稿・外れ値・サンプルの偏りなど）
3. 「何がフォローにつながったか」を知るために、もっと良い指標や比べ方があるか
4. API の仕様について、文書の書き方が間違っているところ

日本語で、重要な順に箇条書き。各項目に「直す案」を1行で添えてください。問題がない項目は書かなくてよい。
"""


def ask(text: str, key: str) -> tuple[str, str]:
    body = {"contents": [{"role": "user", "parts": [{"text": PROMPT}, {"text": "## 文書\n" + text}]}],
            "generationConfig": {"temperature": 0.3}}
    for model in MODELS:
        code, data = _call(model, body, key)
        if code == 200:
            out = "".join(p.get("text", "") for c in data.get("candidates", [])
                          for p in c.get("content", {}).get("parts", []))
            if out.strip():
                return model, out.strip()
    return "", "（Gemini の意見を取得できませんでした）"


def main(argv: list[str]) -> int:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key or not argv:
        print("GEMINI_API_KEY と文書のパスが必要です", file=sys.stderr)
        return 1
    model, answer = ask(Path(argv[0]).read_text(encoding="utf-8"), key)
    print(f"<!-- ask-gemini -->\n## 🔍 Geminiの点検：`{argv[0]}`（{model or '—'}）\n\n{answer[:60000]}")
    return 0 if model else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

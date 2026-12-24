"""Gemini の使用量（トークン・絵の枚数）を呼び出しごとに記録して、月ごとに円で数える。

- 記録：imagegen と review が Gemini を呼ぶたびに record() を呼ぶ。返ってきた usageMetadata
  （入力・出力・考えたトークン、出力の種類ごとの内訳）を1行ずつ USAGE_LOG（既定は out/gemini-usage.jsonl）に足す。
  APIキーやプロンプトの中身は書かない（モデル名・トークン数・枚数・時刻・ワークフロー名だけ）。
- 保存：ワークフローの最後に `python -m autopost.usage push` を呼ぶと、記録を usage-log ブランチの
  usage/<YYYY-MM>/<実行ID>-<試行>-<ジョブ>.jsonl に置く（実行ごとに別のファイルなので、ぶつからない）。
- 集計：`python -m autopost.usage report 2026-12`（月を省くと今月）で、モデルごとの回数・枚数・トークンと、
  下の PRICES（公式の単価、USD／100万トークン）から出した金額を円で出す。為替は環境変数 USD_JPY（既定 155）。
  請求額は消費税（10%）込みなので、税込の目安も並べる。

単価の出典：https://aistudio.google.com/docs/pricing （2026-12-24 確認。Standard の有料枠）
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

BRANCH = "usage-log"

# USD／100万トークン。in＝入力（テキスト・画像・動画）、out＝テキストと考えた分の出力、img＝絵の出力
PRICES = {
    "gemini-3.1-flash-lite-image": {"in": 0.25, "out": 1.50, "img": 30.0},
    "gemini-nano-banana-2.1": {"in": 1.50, "out": 7.50, "img": 30.0},
    "gemini-3.1-flash-image": {"in": 0.50, "out": 3.00, "img": 60.0},
    "gemini-3-pro-image": {"in": 2.00, "out": 12.00, "img": 120.0},
    # レビュー用。latest は 3 Flash を指す前提（単価表に latest の行がないため）
    "gemini-flash-latest": {"in": 0.50, "out": 3.00},
    "gemini-3-flash": {"in": 0.50, "out": 3.00},
    "gemini-2.5-flash": {"in": 0.30, "out": 2.50},
    "gemini-pro-latest": {"in": 2.00, "out": 12.00},
}
# 単価表にないモデルは、いちばん高い組み合わせで見積もる（安く見積もらないため）
FALLBACK = {"in": 2.00, "out": 12.00, "img": 120.0}


def log_path() -> Path:
    return Path(os.environ.get("USAGE_LOG") or "out/gemini-usage.jsonl")


def _usage_of(res: dict) -> dict:
    if not isinstance(res, dict):
        return {}
    u = res.get("usageMetadata") or res.get("usage_metadata") or res.get("usage") or {}
    return u if isinstance(u, dict) else {}


def _tokens(u: dict) -> dict:
    """usageMetadata（generateContent）と usage（interactions）のどちらの形でも、数を取り出す。"""
    def g(*names):
        for n in names:
            v = u.get(n)
            if isinstance(v, (int, float)):
                return int(v)
        return 0

    t = {"in": g("promptTokenCount", "input_tokens", "total_input_tokens"),
         "out": g("candidatesTokenCount", "output_tokens", "total_output_tokens"),
         "think": g("thoughtsTokenCount", "reasoning_tokens", "total_reasoning_tokens", "thought_tokens"),
         "img": 0}
    for key in ("candidatesTokensDetails", "output_tokens_details", "outputTokensDetails", "output_tokens_by_modality"):
        det = u.get(key)
        if isinstance(det, list):
            for d in det:
                if isinstance(d, dict) and str(d.get("modality", "")).upper() == "IMAGE":
                    t["img"] += int(d.get("tokenCount") or d.get("token_count") or d.get("tokens") or 0)
        elif isinstance(det, dict):
            t["img"] += int(det.get("image_tokens") or det.get("IMAGE") or 0)
    return t


def record(model: str, endpoint: str, status: int, res: dict, images: int = 0, size: str = "") -> None:
    """1回の呼び出しを記録する。記録に失敗しても本体の処理は止めない。"""
    try:
        u = _usage_of(res)
        entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model": model, "endpoint": endpoint,
                 "status": status, "images": images, "size": size, "tokens": _tokens(u),
                 "workflow": os.environ.get("GITHUB_WORKFLOW", ""), "ref": os.environ.get("GITHUB_REF_NAME", "")}
        if not u and status == 200:
            entry["no_usage"] = True  # 数が返ってこなかった（集計では枚数から見積もる）
        p = log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as e:  # noqa: BLE001
        print(f"（使用量の記録に失敗：{e}）", file=sys.stderr)


# 1枚あたりのトークン（数が返ってこなかったときの見積もり用。単価表の値）
IMG_TOKENS = {"0.5K": 747, "1K": 1120, "2K": 1680, "4K": 2520}


def cost_usd(e: dict) -> float:
    p = PRICES.get(e.get("model", ""), FALLBACK)
    t = e.get("tokens") or {}
    img_tok = t.get("img", 0)
    if not img_tok and e.get("images"):
        img_tok = IMG_TOKENS.get(e.get("size") or "1K", 1120) * int(e["images"])
    text_out = max(0, t.get("out", 0) - img_tok) if t.get("img") else t.get("out", 0)
    return (t.get("in", 0) * p["in"] + (text_out + t.get("think", 0)) * p["out"]
            + img_tok * p.get("img", p["out"])) / 1_000_000


def _git(*args, cwd=None, check=True) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True).stdout


def push() -> int:
    """記録を usage-log ブランチに置く。記録がなければ何もしない。"""
    src = log_path()
    if not src.exists() or not src.read_text(encoding="utf-8").strip():
        print("Gemini の使用記録はありません")
        return 0
    month = time.strftime("%Y-%m")
    name = "-".join(x for x in [os.environ.get("GITHUB_RUN_ID", str(int(time.time()))),
                                os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
                                os.environ.get("GITHUB_JOB", "local")] if x) + ".jsonl"
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "wt"
        for i in range(3):
            has = _git("ls-remote", "--heads", "origin", BRANCH, check=False).strip()
            if has:
                _git("fetch", "-q", "--depth=1", "origin", BRANCH)
                _git("worktree", "add", "-q", "--detach", str(wt), "FETCH_HEAD")
            else:
                _git("worktree", "add", "-q", "--detach", str(wt))
                _git("checkout", "-q", "--orphan", BRANCH, cwd=wt)
                _git("rm", "-rq", "--cached", ".", cwd=wt, check=False)
                for p in wt.iterdir():
                    if p.name != ".git":
                        subprocess.run(["rm", "-rf", str(p)])
            dest = wt / "usage" / month / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            _git("add", "usage", cwd=wt)
            _git("-c", "user.name=github-actions[bot]",
                 "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit", "-qm", f"Gemini の使用記録 {month}", cwd=wt)
            ok = subprocess.run(["git", "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}"], cwd=wt).returncode == 0
            _git("worktree", "remove", "--force", str(wt), check=False)
            if ok:
                print(f"Gemini の使用記録を {BRANCH} に置きました：usage/{month}/{name}")
                return 0
            time.sleep(3 + i * 3)
    print("::warning::Gemini の使用記録を保存できませんでした")
    return 0


def load(month: str, root: Path | None = None) -> list[dict]:
    rows = []
    if root is None:
        _git("fetch", "-q", "origin", f"{BRANCH}:refs/remotes/origin/{BRANCH}", check=False)
        names = _git("ls-tree", "-r", "--name-only", f"origin/{BRANCH}", f"usage/{month}/", check=False).split()
        texts = [_git("show", f"origin/{BRANCH}:{n}", check=False) for n in names]
    else:
        texts = [p.read_text(encoding="utf-8") for p in sorted((root / "usage" / month).glob("*.jsonl"))]
    for t in texts:
        for line in t.splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    return rows


def report(month: str, rows: list[dict]) -> str:
    rate = float(os.environ.get("USD_JPY") or 155)
    by = defaultdict(lambda: {"calls": 0, "ok": 0, "images": 0, "in": 0, "out": 0, "usd": 0.0})
    for e in rows:
        b = by[e.get("model", "?")]
        b["calls"] += 1
        b["ok"] += 1 if e.get("status") == 200 else 0
        b["images"] += int(e.get("images") or 0)
        t = e.get("tokens") or {}
        b["in"] += t.get("in", 0)
        b["out"] += t.get("out", 0) + t.get("think", 0)
        b["usd"] += cost_usd(e)
    total = sum(b["usd"] for b in by.values())
    lines = [f"Gemini の使用量 {month}（記録 {len(rows)} 件、1ドル={rate:g}円）", "",
             "| モデル | 呼び出し | 絵 | 入力トークン | 出力トークン | 金額 |", "|---|---:|---:|---:|---:|---:|"]
    for m, b in sorted(by.items(), key=lambda x: -x[1]["usd"]):
        lines.append(f"| {m} | {b['calls']} | {b['images']} | {b['in']:,} | {b['out']:,} | {b['usd'] * rate:,.0f}円 |")
    lines += ["", f"合計 約{total * rate:,.0f}円（税抜）／約{total * rate * 1.1:,.0f}円（消費税10%込み）"]
    no_money = sum(1 for e in rows if e.get("status") == 402)
    if no_money:
        lines.append(f"⚠ 残高不足（402）で断られた呼び出しが {no_money} 回あります。チャージが必要です")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "push":
        return push()
    if cmd == "report":
        month = argv[1] if len(argv) > 1 else time.strftime("%Y-%m")
        print(report(month, load(month)))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

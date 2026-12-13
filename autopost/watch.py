"""見張りジョブ：GitHub の定時実行が飛んでも投稿が止まらないようにする（.github/workflows/watch.yml から実行）。

GitHub Actions の schedule（cron）は混んでいると何時間も飛ぶ（12/11〜12/13 は1日1〜2回しか動かなかった）。
そこで、1つのジョブが数時間動き続けて、15分おきに「今投稿するものがあるか」を確かめる。
あれば publish.yml を mode=auto（いつもの定時と同じ判定）で起動する。
ジョブの時間切れ（6時間）の前に、自分（watch.yml）をもう一度起動してから終わるので、見張りは途切れない。
もし鎖が切れても、watch.yml の cron が動いたときにまた始まる。

使い方:
  python -m autopost.watch                  # 5時間半見張って、最後に watch.yml を起動し直す
  python -m autopost.watch --once           # 1回だけ確認（動作確認用）
  python -m autopost.watch --dry-run        # 起動はせず、何をするかだけ表示
オプション:
  --hours 5.5      見張る時間
  --interval 900   確認の間隔（秒）

publish.yml の起動・実行中かどうかの確認には、環境変数 GITHUB_TOKEN と GITHUB_REPOSITORY を使う。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import config

ROOT = config.ROOT
API = "https://api.github.com"
PUBLISH = "publish.yml"
WATCH = "watch.yml"


def api(method: str, path: str, body: dict | None = None) -> dict:
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repo:
        raise RuntimeError("GITHUB_TOKEN と GITHUB_REPOSITORY が必要です")
    req = urllib.request.Request(
        f"{API}/repos/{repo}/{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        raw = res.read()
    return json.loads(raw) if raw else {}


def dispatch(workflow: str, inputs: dict | None = None) -> None:
    api("POST", f"actions/workflows/{workflow}/dispatches", {"ref": "main", "inputs": inputs or {}})


def publish_active() -> bool:
    """publish.yml が今動いている・待っているか（重ねて起動しないため）。"""
    for status in ("in_progress", "queued", "pending", "waiting"):
        runs = api("GET", f"actions/workflows/{PUBLISH}/runs?status={status}&per_page=1")
        if runs.get("total_count"):
            return True
    return False


def refresh() -> None:
    """最新の main を取ってくる（投稿済みになったものは queue から消えているので、二重に起動しない）。
    手元の作業を消さないように、GitHub Actions の中でだけ動く。"""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    try:
        subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=ROOT, check=True, timeout=120)
        subprocess.run(["git", "reset", "-q", "--hard", "FETCH_HEAD"], cwd=ROOT, check=True, timeout=60)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"・main を取れませんでした（前の状態のまま確認します）: {e}")


def check_due() -> tuple[bool, str]:
    """python -m autopost.publish check を別プロセスで動かして、(投稿するものがあるか, アカウント) を返す。"""
    with tempfile.NamedTemporaryFile("r", suffix=".txt") as out:
        env = dict(os.environ, GITHUB_OUTPUT=out.name)
        res = subprocess.run([sys.executable, "-m", "autopost.publish", "check"], cwd=ROOT, env=env,
                             capture_output=True, text=True, timeout=300)
        values = dict(line.split("=", 1) for line in Path(out.name).read_text().splitlines() if "=" in line)
    if res.returncode != 0:
        print(res.stdout[-2000:], res.stderr[-2000:])
        raise RuntimeError(f"publish check が失敗しました（終了コード {res.returncode}）")
    return values.get("due") == "true", values.get("accounts", "")


def tick(dry_run: bool = False) -> str:
    """1回分の確認。何をしたかを返す。"""
    refresh()
    due, accounts = check_due()
    now = config.now_jst()
    if not due:
        return f"{now:%m/%d %H:%M} 投稿するものなし"
    if publish_active():
        return f"{now:%m/%d %H:%M} 投稿するものあり（{accounts}）。publish が動いているので待ちます"
    if not dry_run:
        dispatch(PUBLISH, {"mode": "auto"})
    return f"{now:%m/%d %H:%M} 投稿するものあり（{accounts}）→ publish を起動{'（dry-run なので起動せず）' if dry_run else ''}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="投稿の見張り")
    ap.add_argument("--hours", type=float, default=5.5)
    ap.add_argument("--interval", type=int, default=900)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    end = time.monotonic() + args.hours * 3600
    errors = 0
    while True:
        try:
            print(tick(args.dry_run), flush=True)
            errors = 0
        except (RuntimeError, OSError, urllib.error.URLError, subprocess.TimeoutExpired) as e:
            errors += 1
            print(f"⚠ 確認に失敗しました（{errors}回目）: {e}", flush=True)
        if args.once or time.monotonic() + args.interval > end:
            break
        time.sleep(args.interval)

    if args.once or args.dry_run:
        return 0
    # 時間切れの前に次の見張りを起動する（同じ concurrency グループなので、このジョブが終わってから始まる）
    for attempt in range(5):
        try:
            dispatch(WATCH)
            print("次の見張りを起動しました", flush=True)
            return 0
        except (RuntimeError, OSError, urllib.error.URLError) as e:
            print(f"⚠ 次の見張りを起動できませんでした（{attempt + 1}回目）: {e}", flush=True)
            time.sleep(60)
    return 1  # 失敗のメールで気づけるように。cron が動けばまた始まる


if __name__ == "__main__":
    sys.exit(main())

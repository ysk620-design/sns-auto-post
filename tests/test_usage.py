import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from autopost import usage


class UsageTest(unittest.TestCase):
    def test_tokens_generate_content(self):
        res = {"usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 1300, "thoughtsTokenCount": 50,
                                 "candidatesTokensDetails": [{"modality": "IMAGE", "tokenCount": 1120},
                                                             {"modality": "TEXT", "tokenCount": 180}]}}
        self.assertEqual(usage._tokens(usage._usage_of(res)), {"in": 100, "out": 1300, "think": 50, "img": 1120})

    def test_tokens_interactions(self):
        res = {"usage": {"total_input_tokens": 30, "total_output_tokens": 1120}}
        t = usage._tokens(usage._usage_of(res))
        self.assertEqual((t["in"], t["out"]), (30, 1120))

    def test_cost_image_from_tokens_and_from_count(self):
        e = {"model": "gemini-3.1-flash-lite-image", "images": 1,
             "tokens": {"in": 0, "out": 1120, "think": 0, "img": 1120}}
        self.assertAlmostEqual(usage.cost_usd(e), 0.0336, places=4)
        # 数が返ってこなかったときは枚数と大きさから見積もる
        e2 = {"model": "gemini-nano-banana-2.1", "images": 1, "size": "2K", "tokens": {}}
        self.assertAlmostEqual(usage.cost_usd(e2), 0.0504, places=4)

    def test_record_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "u.jsonl"
            with mock.patch.dict(os.environ, {"USAGE_LOG": str(log), "USD_JPY": "150"}):
                usage.record("gemini-flash-latest", "generateContent", 200,
                             {"usageMetadata": {"promptTokenCount": 1_000_000, "candidatesTokenCount": 0}})
                usage.record("gemini-3.1-flash-lite-image", "interactions", 500, {})
                rows = [json.loads(x) for x in log.read_text().splitlines()]
                self.assertEqual(len(rows), 2)
                self.assertNotIn("key", json.dumps(rows))
                text = usage.report("2026-12", rows)
            self.assertIn("75円", text)  # 100万トークン × 0.5ドル × 150円
            self.assertIn("合計 約75円", text)

    def test_push_to_branch(self):
        with tempfile.TemporaryDirectory() as d:
            remote, work = Path(d) / "remote.git", Path(d) / "work"
            subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
            subprocess.run(["git", "init", "-q", str(work)], check=True)
            (work / "a.txt").write_text("x")
            g = ["git", "-C", str(work), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
            subprocess.run(g + ["add", "."], check=True)
            subprocess.run(g + ["commit", "-qm", "init"], check=True)
            subprocess.run(g + ["remote", "add", "origin", str(remote)], check=True)
            log = Path(d) / "u.jsonl"
            log.write_text('{"model": "m"}\n')
            cwd = os.getcwd()
            try:
                os.chdir(work)
                for run_id in ("1", "2"):
                    with mock.patch.dict(os.environ, {"USAGE_LOG": str(log), "GITHUB_RUN_ID": run_id,
                                                      "GITHUB_JOB": "render"}):
                        self.assertEqual(usage.push(), 0)
                files = subprocess.run(["git", "--git-dir", str(remote), "ls-tree", "-r", "--name-only",
                                        usage.BRANCH], capture_output=True, text=True).stdout.split()
            finally:
                os.chdir(cwd)
            self.assertEqual(len(files), 2)
            self.assertTrue(all(f.startswith("usage/") for f in files))
            self.assertNotIn("a.txt", files)  # 本体のファイルは入れない


if __name__ == "__main__":
    unittest.main()

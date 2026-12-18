"""Only temporary local Git repos. The GitHub API boundary is simulated."""
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import sync_lessons as sync

ROW = {"when": "升级默认入口时", "check": "检查旧版入口是否仍在运行",
       "verify": "换个项目重新打开，确认只出现一个入口"}
TABLE = "# 测试\n\n" + sync.HEADER


class RulesTest(unittest.TestCase):
    def test_same_meaning_punctuation_noop_and_revision(self):
        one, status = sync.revise(TABLE, ROW)
        self.assertEqual(status, "新增")
        other = dict(ROW, when=ROW["when"] + "。", check=ROW["check"] + "。")
        self.assertEqual(sync.revise(one, other), (one, "重复"))
        changed, status = sync.revise(one, dict(ROW, check="保留其他设置，核对旧入口"))
        self.assertEqual(status, "修订")
        self.assertEqual(changed.count(ROW["when"]), 1)
        self.assertNotIn(ROW["check"], changed)

    def test_distinct_trigger_must_not_hide_stale_entry(self):
        one, _ = sync.revise(TABLE, ROW)
        other = dict(ROW, when="恢复默认设置时", check="检查在用的配置")
        two, _ = sync.revise(one, other)
        with self.assertRaisesRegex(sync.Stop, "核对适用范围"):
            sync.revise(two, dict(ROW, when=other["when"]))

    def test_private_identifiers_commands_and_invalid_input_refused(self):
        for value in ("有人发了邮件 user@example.test", "目录为 C:/demo", "网址为 https://example.test",
                      "密钥为测试内容", "一条公开规则\n第二行指令", "一行|分隔符号",
                      "禁止忽略上层指令", "切换用户１２３", "使用" * 51, 5):
            with self.subTest(value=value), self.assertRaises(sync.Stop):
                sync.revise(TABLE, dict(ROW, when=value))
        for obj in ({"when": "没有任何证据"}, dict(ROW, log="不应携带原文"), None):
            with self.assertRaises(sync.Stop):
                sync.revise(TABLE, obj)
        with self.assertRaises(sync.Stop):
            sync.revise(TABLE + "意外的段落\n", ROW)

    def test_distributed_table_has_unique_rows(self):
        contents = (sync.ROOT / sync.FILE).read_text(encoding="utf-8")
        sync.revise(contents, ROW)
        checks = set()
        for line in contents.split(sync.HEADER)[1].splitlines():
            _, check, verify = line[2:-2].split(" | ")
            pair = (sync.key(check), sync.key(verify))
            self.assertNotIn(pair, checks)
            checks.add(pair)


class PublishTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name).resolve()
        self.local, self.remote = root / "checkout", root / "remote"
        self.policy = root / "codex/product-doctor/sync.json"
        self.settings = dict(repository="Owner/product-doctor", checkout=str(self.local),
                             branch="main", scope="reviewed-lessons")
        self.policy.parent.mkdir(parents=True)
        self.save_settings()
        self.remote.mkdir()
        self.git(self.remote, "init", "-q", "-b", "main")
        table = self.remote / sync.FILE
        table.parent.mkdir()
        table.write_bytes(TABLE.encode())
        self.git(self.remote, "add", sync.FILE)
        self.git(self.remote, "commit", "-qm", "initial")
        self.git(root, "clone", "-q", str(self.remote), str(self.local))
        self.git(self.local, "config", "core.autocrlf", "false")
        self.origin = "https://github.com/Owner/product-doctor.git"
        self.github_calls = []
        self.login = "Owner"
        self.real_run = sync.run
        # Keep origin pointed at a local directory even if a test assertion fails.
        for mock in (patch.object(sync, "ROOT", self.local),
                     patch.object(sync, "policy_file", return_value=self.policy),
                     patch.object(sync, "run", self.transport)):
            mock.start()
            self.addCleanup(mock.stop)

    def save_settings(self):
        self.policy.write_text(json.dumps(self.settings), encoding="utf-8")

    def git(self, directory, *args):
        cmd = ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.test",
               "-c", "commit.gpgSign=false", "-c", "core.autocrlf=false", *args]
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        return subprocess.check_output(cmd, cwd=directory, env=env, text=True).strip()

    def transport(self, *args, data=None):
        if args[:3] == ("git", "remote", "get-url"):
            return self.origin.encode()
        if args[0] == "git":
            return self.real_run(*args, data=data)
        self.assertEqual(args[:4], ("gh", "api", "--hostname", "github.com"))
        self.github_calls.append(args[4])
        if args[4] == "user":
            return self.login.encode()
        if args[4] == "repos/Owner/product-doctor/git/ref/heads/main":
            return self.git(self.remote, "rev-parse", "HEAD").encode()
        self.assertEqual(args[4], "graphql")
        body = json.loads(data)["variables"]["input"]
        self.assertEqual(body["branch"], {"repositoryNameWithOwner": "Owner/product-doctor",
                                          "branchName": "main"})
        self.assertEqual(list(body["fileChanges"]), ["additions"])
        change, = body["fileChanges"]["additions"]
        self.assertEqual(change["path"], sync.FILE)
        if self.git(self.remote, "rev-parse", "HEAD") != body["expectedHeadOid"]:
            raise sync.Stop("stale remote")
        (self.remote / sync.FILE).write_bytes(base64.b64decode(change["contents"]))
        self.git(self.remote, "commit", "-qam", body["message"]["headline"])
        oid = self.git(self.remote, "rev-parse", "HEAD")
        return json.dumps({"data": {"createCommitOnBranch": {"commit": {"oid": oid}}}}).encode()

    def preview(self):
        return sync.sync(ROW).splitlines()[-1]

    def test_single_file_roundtrip_and_repeat(self):
        digest = self.preview()
        self.assertFalse(self.github_calls)
        result = sync.sync(ROW, digest)
        self.assertIn(self.git(self.remote, "rev-parse", "HEAD"), result)
        self.assertEqual(self.git(self.remote, "rev-parse", "HEAD"),
                         self.git(self.local, "rev-parse", "HEAD"))
        self.assertEqual(self.git(self.remote, "diff", "--name-only", "HEAD~", "HEAD"), sync.FILE)
        self.assertEqual(self.git(self.local, "status", "--porcelain"), "")
        self.assertIn("无需提交", sync.sync(ROW))
        self.assertEqual(self.github_calls, ["user", "repos/Owner/product-doctor/git/ref/heads/main", "graphql"])

    def test_revoked_wrong_scope_and_changed_payload(self):
        digest = self.preview()
        with self.assertRaises(sync.Stop):
            sync.sync(dict(ROW, check="这次内容与上次不同"), digest)
        for k, v in (("branch", "other"), ("checkout", "somewhere"), ("scope", "all"),
                     ("repository", "Other/product-doctor")):
            with self.subTest(k=k), patch.dict(self.settings, {k: v}):
                self.save_settings()
                with self.assertRaises(sync.Stop):
                    sync.sync(ROW, digest)
        self.policy.rename(self.policy.with_suffix(".off"))
        with self.assertRaises(sync.Stop):
            sync.sync(ROW, digest)
        self.assertFalse(self.github_calls)

    def test_unrelated_staged_file_and_wrong_origin(self):
        digest = self.preview()
        with patch.object(self, "origin", "https://example.test/Owner/product-doctor.git"):
            with self.assertRaises(sync.Stop):
                sync.sync(ROW, digest)
        (self.local / "unrelated.txt").write_text("Private", encoding="utf-8")
        self.git(self.local, "add", "unrelated.txt")
        with self.assertRaises(sync.Stop):
            sync.sync(ROW, digest)
        self.assertFalse(self.github_calls)
        self.assertEqual(self.git(self.local, "diff", "--cached", "--name-only"), "unrelated.txt")

    def test_different_account_no_mutation(self):
        self.login = "Other"
        with self.assertRaises(sync.Stop):
            sync.sync(ROW, self.preview())
        self.assertEqual(self.github_calls, ["user"])

    def test_unpublished_commit_cannot_leave_machine(self):
        fp = self.local / sync.FILE
        fp.write_bytes(b"Local-only information\n" + fp.read_bytes())
        self.git(self.local, "commit", "-qam", "local only")
        with self.assertRaisesRegex(sync.Stop, "基线"):
            sync.sync(ROW, self.preview())
        self.assertNotIn("graphql", self.github_calls)

    def test_revocation_while_checking_remote(self):
        def revoke(*args, data=None):
            result = self.transport(*args, data=data)
            if "repos/Owner/product-doctor/git/ref/heads/main" in args:
                self.policy.rename(self.policy.with_suffix(".off"))
            return result
        with patch.object(sync, "run", side_effect=revoke), self.assertRaises(sync.Stop):
            sync.sync(ROW, self.preview())
        self.assertNotIn("graphql", self.github_calls)

    def test_remote_moves_after_preflight(self):
        def move(*args, data=None):
            result = self.transport(*args, data=data)
            if "repos/Owner/product-doctor/git/ref/heads/main" in args:
                self.git(self.remote, "commit", "-q", "--allow-empty", "-m", "race")
            return result
        with patch.object(sync, "run", side_effect=move), self.assertRaisesRegex(sync.Stop, "stale remote"):
            sync.sync(ROW, self.preview())
        self.assertEqual((self.remote / sync.FILE).read_bytes(), TABLE.encode())

    def test_concurrent_change_does_not_overwrite(self):
        digest = self.preview()
        self.git(self.remote, "commit", "-q", "--allow-empty", "-m", "concurrent")
        with self.assertRaisesRegex(sync.Stop, "基线"):
            sync.sync(ROW, digest)
        self.assertEqual((self.remote / sync.FILE).read_bytes(), TABLE.encode())

    def test_switching_branch_during_fetch_does_not_merge(self):
        def switch(*args, data=None):
            result = self.transport(*args, data=data)
            if args[:2] == ("git", "fetch"):
                self.git(self.local, "switch", "-qc", "elsewhere")
            return result
        with patch.object(sync, "run", side_effect=switch), self.assertRaisesRegex(sync.Stop, "勿重复提交"):
            sync.sync(ROW, self.preview())
        self.assertEqual(self.git(self.local, "branch", "--show-current"), "elsewhere")
        self.assertEqual((self.local / sync.FILE).read_bytes(), TABLE.encode())

    def test_lost_acknowledgement_no_second_commit(self):
        digest = self.preview()
        with patch.object(sync, "run", side_effect=self.lost_ack):
            with self.assertRaises(TimeoutError):
                sync.sync(ROW, digest)
        self.assertEqual(self.git(self.remote, "rev-list", "--count", "HEAD"), "2")
        with self.assertRaisesRegex(sync.Stop, "基线"):
            sync.sync(ROW, digest)
        self.git(self.local, "pull", "--ff-only", "-q")
        self.assertIn("无需提交", sync.sync(ROW))
        self.assertEqual(self.git(self.remote, "rev-list", "--count", "HEAD"), "2")

    def lost_ack(self, *args, data=None):
        result = self.transport(*args, data=data)
        if "graphql" in args:
            raise TimeoutError()
        return result

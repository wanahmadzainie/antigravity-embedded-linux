#!/usr/bin/env python3
"""Unit and integration tests for scripts/check-commit-msg.py and hooks/commit-msg."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR_PATH = REPO_ROOT / "scripts" / "check-commit-msg.py"
HOOK_PATH = REPO_ROOT / "hooks" / "commit-msg"


def load_validator():
    spec = importlib.util.spec_from_file_location("check_commit_msg", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ccm = load_validator()


class ValidCommitMessageTests(unittest.TestCase):
    def test_standard_feature_commit(self) -> None:
        msg = (
            "spi: cadence: add runtime PM autosuspend support\n"
            "\n"
            "Enable runtime PM autosuspend for the Cadence SPI controller so idle\n"
            "buses gate their interface clocks during low-power operation.\n"
            "\n"
            "Signed-off-by: Jane Doe <jane.doe@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed())
        self.assertEqual(res.errors, [])
        self.assertEqual(res.warnings, [])

    def test_bugfix_with_long_unwrapped_fixes_tag(self) -> None:
        msg = (
            "net: phy: fix link status race on resume\n"
            "\n"
            "Hold the PHY lock across state restoration during resume so polling\n"
            "does not observe a partially initialized link state.\n"
            "\n"
            'Fixes: 1234567890ab ("net: phy: add asynchronous link status polling during system suspend and resume")\n'
            "Reported-by: Bob Smith <bob@example.org>\n"
            "Closes: https://lore.kernel.org/netdev/example-thread-id-1234567890/\n"
            "Reviewed-by: Carol White <carol@example.org>\n"
            "Acked-by: Dave Green <dave@example.org>\n"
            "Tested-by: Eve Black <eve@example.org>\n"
            "Suggested-by: Frank Gray <frank@example.org>\n"
            "Link: https://lore.kernel.org/r/20260101000000.1234-1-jane@example.com\n"
            "Cc: stable@vger.kernel.org\n"
            "Signed-off-by: Jane Doe <jane.doe@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed(strict=True), res.issues)

    def test_nested_subsystem_prefixes(self) -> None:
        for subject in (
            "arm64: dts: rockchip: enable uart2 on rk3588",
            "drm/accel: ivpu: fix firmware boot timeout",
            "dt-bindings: i2c: document vendor,sensor-123",
        ):
            msg = f"{subject}\n\nExplain why this change is needed.\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
            res = ccm.validate_message(msg)
            self.assertFalse(res.failed(strict=True), f"{subject}: {res.issues}")

    def test_long_url_and_commit_ref_exemptions(self) -> None:
        msg = (
            "mm: slab: avoid warning on zero-size allocation\n"
            "\n"
            "See the upstream discussion for full reproduction details:\n"
            "https://lore.kernel.org/linux-mm/20260101120000.999999-1-very-long-message-id@example.com/\n"
            'This follows commit 0123456789abcdef ("mm: slab: tighten zero-size allocation checks across all caches").\n'
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed(strict=True), res.issues)

    def test_indented_log_and_stack_trace_exemption(self) -> None:
        msg = (
            "i2c: designware: guard against spurious IRQ\n"
            "\n"
            "Observed the following kernel splat on cold boot:\n"
            "\n"
            "  [    1.234567] WARNING: CPU: 0 PID: 1 at drivers/i2c/busses/i2c-designware-master.c:420 i2c_dw_isr+0x124/0x180\n"
            "\tdrivers/i2c/busses/i2c-designware-master.c:420:12: error: very long compiler diagnostic line exceeding seventy-five characters\n"
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed(strict=True), res.issues)

    def test_codeveloped_by_with_matching_signed_off_by(self) -> None:
        msg = (
            "crypto: pqc: add ML-KEM key encapsulation\n"
            "\n"
            "Implement FIPS 203 ML-KEM-768 key encapsulation in the HSM driver.\n"
            "\n"
            "Co-developed-by: Alice Chen <alice@example.com>\n"
            "Signed-off-by: Alice Chen <alice@example.com>\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed(strict=True), res.issues)

    def test_strips_git_comments_and_scissors_diff(self) -> None:
        msg = (
            "gpio: omap: fix debounce clock leak on remove\n"
            "\n"
            "Release the debounce clock on device teardown.\n"
            "# A temporary comment line inside the message\n"
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
            "# Please enter the commit message for your changes.\n"
            "# ------------------------ >8 ------------------------\n"
            "# Do not modify or remove the line above.\n"
            "diff --git a/drivers/gpio/gpio-omap.c b/drivers/gpio/gpio-omap.c\n"
            "+this_is_a_very_long_diff_line_well_over_seventy_five_characters_that_must_be_ignored();\n"
        )
        res = ccm.validate_message(msg)
        self.assertFalse(res.failed(strict=True), res.issues)

    def test_auto_generated_commits_skipped_unless_strict(self) -> None:
        for subject in (
            "Merge branch 'for-next' into master",
            'Revert "arm64: dts: enable foo"',
            "fixup! net: phy: fix link status race",
            "squash! net: phy: fix link status race",
        ):
            res_default = ccm.validate_message(subject + "\n", strict=False)
            self.assertTrue(res_default.skipped, subject)
            self.assertFalse(res_default.failed(strict=False))

            res_strict = ccm.validate_message(subject + "\n", strict=True)
            self.assertFalse(res_strict.skipped, subject)
            self.assertTrue(res_strict.failed(strict=True))

    def test_warnings_pass_default_and_fail_strict(self) -> None:
        # 60-char subject (> 50, <= 75) and 74-char body line (> 72, <= 75)
        subject = "arm64: dts: rockchip: enable pci express controller on board"
        body = "a" * 74
        self.assertEqual(len(subject), 60)
        msg = f"{subject}\n\n{body}\n\nSigned-off-by: Jane Doe <jane@example.com>\n"

        res = ccm.validate_message(msg, strict=False)
        self.assertEqual(res.errors, [])
        self.assertEqual(len(res.warnings), 2)
        self.assertFalse(res.failed(strict=False))
        self.assertTrue(res.failed(strict=True))


class InvalidCommitMessageTests(unittest.TestCase):
    def assertHasRule(self, res: ccm.ValidationResult, rule: str) -> None:
        rules = {issue.rule for issue in res.errors}
        self.assertIn(rule, rules, f"Expected error rule '{rule}', got: {res.issues}")

    def test_missing_subsystem_prefix(self) -> None:
        for bad_subject in (
            "Fix null pointer dereference",
            "Fix the build error: missing header",
            "net:missing space after colon",
            "net: ",
        ):
            msg = f"{bad_subject}\n\nBody.\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
            res = ccm.validate_message(msg)
            self.assertTrue(res.failed())
            self.assertHasRule(res, "subject-prefix")

    def test_subject_exceeds_75_chars(self) -> None:
        subject = "arm64: dts: " + "a" * 65  # 77 chars
        msg = f"{subject}\n\nBody.\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "subject-length")

    def test_subject_trailing_period(self) -> None:
        msg = "net: phy: fix link status race.\n\nBody.\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "subject-trailing-period")

    def test_missing_blank_line_after_subject(self) -> None:
        msg = (
            "net: phy: fix link status race\n"
            "Body immediately on line 2.\n"
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "subject-blank-line")

    def test_body_line_exceeds_75_chars(self) -> None:
        long_line = (
            "This prose line is definitely longer than seventy-five characters in total length."
        )
        msg = (
            "net: phy: fix link status race\n"
            "\n"
            f"{long_line}\n"
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        self.assertGreater(len(long_line), 75)
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "body-line-length")

    def test_malformed_fixes_tags(self) -> None:
        bad_fixes = [
            'Fixes: 12345678 ("too short sha")',
            'Fixes: 1234567890AB ("uppercase hex")',
            "Fixes: 1234567890ab missing parens",
            "Fixes: 1234567890ab ('single quotes')",
            'Fixes: 1234567890ab ("wrapped onto\n  a second indented line")',
            'Fixes: 1234567890ab ("wrapped onto\na second unindented line")',
        ]
        for fixes_block in bad_fixes:
            msg = (
                "net: phy: fix link status race\n"
                "\n"
                "Explain root cause.\n"
                "\n"
                f"{fixes_block}\n"
                "Signed-off-by: Jane Doe <jane@example.com>\n"
            )
            res = ccm.validate_message(msg)
            self.assertTrue(res.failed(), fixes_block)
            self.assertHasRule(res, "trailer-fixes-format")

    def test_missing_signed_off_by(self) -> None:
        msg = (
            "net: phy: fix link status race\n"
            "\n"
            "Explain root cause without DCO sign-off.\n"
        )
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "trailer-missing-sob")

    def test_blank_line_inside_trailers(self) -> None:
        msg = (
            "net: phy: fix link status race\n"
            "\n"
            "Explain root cause.\n"
            "\n"
            'Fixes: 1234567890ab ("net: phy: add polling")\n'
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "trailer-blank-line")

    def test_missing_or_extra_blank_line_before_trailers(self) -> None:
        msg_missing = (
            "net: phy: fix link status race\n"
            "\n"
            "Explain root cause.\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res_missing = ccm.validate_message(msg_missing)
        self.assertTrue(res_missing.failed())
        self.assertHasRule(res_missing, "trailer-separation")

        msg_extra = (
            "net: phy: fix link status race\n"
            "\n"
            "Explain root cause.\n"
            "\n"
            "\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res_extra = ccm.validate_message(msg_extra)
        self.assertTrue(res_extra.failed())
        self.assertHasRule(res_extra, "trailer-separation")

    def test_codeveloped_by_without_matching_sob(self) -> None:
        msg = (
            "crypto: pqc: add ML-KEM key encapsulation\n"
            "\n"
            "Explain change.\n"
            "\n"
            "Co-developed-by: Alice Chen <alice@example.com>\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "trailer-codeveloped-sob")

    def test_trailer_casing_and_spelling(self) -> None:
        msg = (
            "net: phy: fix link status race\n"
            "\n"
            "Explain root cause.\n"
            "\n"
            "Reviewed-By: Carol White <carol@example.org>\n"
            "Ack-by: Dave Green <dave@example.org>\n"
            "links: https://lore.kernel.org/r/example\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        res = ccm.validate_message(msg)
        self.assertTrue(res.failed())
        self.assertHasRule(res, "trailer-casing")
        self.assertHasRule(res, "trailer-spelling")


class CLIIntegrationTests(unittest.TestCase):
    def run_cmd(self, cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None):
        return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False)

    def test_file_mode_and_hook_wrapper(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            good_file = tmp / "good.txt"
            bad_file = tmp / "bad.txt"
            good_file.write_text(
                "clk: zynqmp: validate divider rate\n\nExplain why.\n\nSigned-off-by: Jane Doe <jane@example.com>\n",
                encoding="utf-8",
            )
            bad_file.write_text("Bad subject.\n", encoding="utf-8")

            r_good = self.run_cmd([sys.executable, "-B", str(VALIDATOR_PATH), str(good_file)])
            self.assertEqual(r_good.returncode, 0, r_good.stderr)

            r_bad = self.run_cmd([sys.executable, "-B", str(VALIDATOR_PATH), str(bad_file)])
            self.assertEqual(r_bad.returncode, 1)
            self.assertIn("subject-prefix", r_bad.stderr)
            self.assertIn("subject-trailing-period", r_bad.stderr)

            # Thin hooks/commit-msg wrapper works directly and via symlink
            r_hook = self.run_cmd([str(HOOK_PATH), str(good_file)])
            self.assertEqual(r_hook.returncode, 0, r_hook.stderr)

            sym_hook = tmp / "commit-msg"
            sym_hook.symlink_to(HOOK_PATH)
            r_sym = self.run_cmd([str(sym_hook), str(bad_file)])
            self.assertEqual(r_sym.returncode, 1)
            self.assertIn("subject-prefix", r_sym.stderr)

    def test_git_range_mode_and_core_hooks_path(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            repo.mkdir()
            self.assertEqual(self.run_cmd(["git", "init", "-q"], cwd=repo).returncode, 0)
            self.assertEqual(
                self.run_cmd(["git", "config", "user.name", "Jane Doe"], cwd=repo).returncode, 0
            )
            self.assertEqual(
                self.run_cmd(["git", "config", "user.email", "jane@example.com"], cwd=repo).returncode, 0
            )
            # Point core.hooksPath to our hooks/ directory
            self.assertEqual(
                self.run_cmd(["git", "config", "core.hooksPath", str(HOOK_PATH.parent)], cwd=repo).returncode,
                0,
            )

            # Commit with invalid message should be rejected by the git hook
            (repo / "a.txt").write_text("hello\n", encoding="utf-8")
            self.run_cmd(["git", "add", "a.txt"], cwd=repo)
            bad_commit = self.run_cmd(["git", "commit", "-m", "Missing prefix."], cwd=repo)
            self.assertNotEqual(bad_commit.returncode, 0)
            self.assertIn("subject-prefix", bad_commit.stderr)

            # Valid commit succeeds through the hook
            good_commit = self.run_cmd(
                ["git", "commit", "-s", "-m", "core: add initial test file"], cwd=repo
            )
            self.assertEqual(good_commit.returncode, 0, good_commit.stderr)

            # Add a second valid commit and validate range via --git
            (repo / "b.txt").write_text("world\n", encoding="utf-8")
            self.run_cmd(["git", "add", "b.txt"], cwd=repo)
            self.assertEqual(
                self.run_cmd(
                    ["git", "commit", "-s", "-m", "core: add second test file"], cwd=repo
                ).returncode,
                0,
            )

            r_range = self.run_cmd(
                [sys.executable, "-B", str(VALIDATOR_PATH), "--repo", str(repo), "--git", "HEAD~1..HEAD"]
            )
            self.assertEqual(r_range.returncode, 0, r_range.stderr)
            self.assertIn("OK: 1/1 commit(s) validated", r_range.stdout)

            # Bypass hook with --no-verify to create a bad commit and catch it with --git
            (repo / "c.txt").write_text("bad\n", encoding="utf-8")
            self.run_cmd(["git", "add", "c.txt"], cwd=repo)
            self.assertEqual(
                self.run_cmd(
                    ["git", "commit", "--no-verify", "-m", "Bad commit without DCO."], cwd=repo
                ).returncode,
                0,
            )

            r_fail = self.run_cmd(
                [sys.executable, "-B", str(VALIDATOR_PATH), "--repo", str(repo), "--git", "HEAD~2..HEAD"]
            )
            self.assertEqual(r_fail.returncode, 1)
            self.assertIn("FAIL: 1/2 commit(s) failed", r_fail.stderr)

            # Invalid rev-range returns exit code 2
            r_invalid = self.run_cmd(
                [sys.executable, "-B", str(VALIDATOR_PATH), "--repo", str(repo), "--git", "HEAD~99..HEAD"]
            )
            self.assertEqual(r_invalid.returncode, 2)


if __name__ == "__main__":
    unittest.main()

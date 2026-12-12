"""Compare actual pre-commit v4.7.0 with RepoOps evidence binding.

Only disposable repositories and intentionally synthetic local hooks.
This is a scope comparison, not a vulnerability or superiority claim.
"""
import json
from importlib.metadata import version
from pathlib import Path
import subprocess
import sys
import tempfile

from repoops.verification import CommandDefinition, execute_verification_plan


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


def setup(root, mode):
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    (root / "README.md").write_text("synthetic fixture\n", encoding="utf8")
    entries = {
        "normal": ["python", "-c", "print('ok')"],
        "failure": ["python", "-c", "raise SystemExit(1)"],
        "dirty": ["python", "-c", "from pathlib import Path; Path('README.md').write_text('changed')"],
        "head": ["git", "commit", "--allow-empty", "-m", "fixture-only head change"],
    }
    import shlex
    config = {"repos": [{"repo": "local", "hooks": [{
        "id": "fixture", "name": "fixture", "entry": shlex.join(entries[mode]),
        "language": "system", "pass_filenames": False, "always_run": True,
    }]}]}
    # JSON is valid YAML. Local system hook: no downloaded hook or network target.
    (root / ".pre-commit-config.yaml").write_text(json.dumps(config), encoding="utf8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "baseline")


def main():
    assert version("pre-commit") == "4.7.0"
    command = (sys.executable, "-m", "pre_commit", "run", "--all-files", "--color", "never")
    expected = {"normal": (0, "VERIFIED"), "failure": (1, "FAILED"),
                "dirty": (1, "INDETERMINATE"), "head": (0, "INDETERMINATE")}
    rows = []
    with tempfile.TemporaryDirectory(prefix="repoops-precommit-") as folder:
        for mode, (exit_expected, receipt_expected) in expected.items():
            raw, wrapped = Path(folder) / (mode + "-raw"), Path(folder) / (mode + "-wrapped")
            setup(raw, mode)
            setup(wrapped, mode)
            before = git(raw, "rev-parse", "HEAD")
            proc = subprocess.run(command, cwd=raw, capture_output=True, text=True, timeout=30)
            raw_head_changed = git(raw, "rev-parse", "HEAD") != before
            raw_dirty = bool(git(raw, "status", "--porcelain"))
            definition = CommandDefinition("fixture.precommit", "4.7.0", command)
            receipt = execute_verification_plan(wrapped, {"request_id": mode, "commands": ["fixture.precommit"]},
                                                registry={definition.command_id: definition})
            assert proc.returncode == exit_expected, (mode, proc.stdout, proc.stderr)
            assert receipt.commands[0].exit_code == exit_expected, receipt.to_dict()
            assert receipt.outcome.value == receipt_expected, (mode, receipt.to_dict())
            assert raw_head_changed == (mode == "head")
            assert raw_dirty == (mode == "dirty")
            rows.append({"case": mode, "precommit_exit": proc.returncode,
                         "raw_head_changed": raw_head_changed, "raw_dirty": raw_dirty,
                         "repoops_outcome": receipt.outcome.value})
    print(json.dumps({"scope": "four synthetic local hooks with actual pre-commit; not a comparison of all pre-commit policies or independent adoption", "version": version("pre-commit"), "cases": rows}, indent=2))


if __name__ == "__main__":
    main()

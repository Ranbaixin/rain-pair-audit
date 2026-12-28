# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Check the standalone file and its axiom reports using Lean 4.36.0."""

import argparse
import hashlib
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = "3ef820ac9f76e6f5353034d41244210864c359c345b64712453d2c9bd44d28c4"
SAFE = {"propext", "Classical.choice", "Quot.sound"}
REQUIRED = {
    "potentials", "decomposition", "preserved", "score_identity", "sharp_lower",
    "reverse", "opposite", "half_cap", "shortfall", "inactive", "distinct_credit", "rank_identity",
}


def run(build):
    if not __debug__:
        raise SystemExit("Run without Python optimization flags.")
    os.umask(0o077)
    source = ROOT / "Paired.lean"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest == SOURCE, digest
    text = source.read_text(encoding="utf-8")
    names = set(re.findall(r"^theorem (\w+)", text, re.M))
    assert REQUIRED == names
    assert set(re.findall(r"^#print axioms (\w+)", text, re.M)) == names
    assert not re.search(r"\b(sorry|admit|axiom|unsafe|native_decide)\b", text)
    assert re.findall(r"^import (.*)$", text, re.M) == ["Init"]
    build = build.resolve()
    build.mkdir(mode=0o700)
    env = dict(os.environ, LEAN_PATH=str(build), LEAN_NUM_THREADS="1")

    def call(*argv):
        p = subprocess.run(
            argv,
            env=env,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if p.stdout:
            print(p.stdout.rstrip(), flush=True)
        p.check_returncode()
        assert "warning:" not in p.stdout and "error:" not in p.stdout
        return p.stdout

    version = call("lean", "--version")
    assert re.search(r"\bversion 4\.36\.0,", version)
    print("Source SHA-256", digest, flush=True)
    result = call("lean", "-j1", "-o", str(build / "Paired.olean"), "Paired.lean")
    checked = {}
    for line in result.splitlines():
        m = re.fullmatch(
            r"'Paired\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[([^]]+)\])",
            line,
        )
        assert m and m[1] in names and m[1] not in checked, line
        axioms = set(m[2].split(", ")) if m[2] else set()
        assert axioms <= SAFE, (m[1], axioms)
        checked[m[1]] = axioms
    assert set(checked) == names
    print("Axiom reports checked", len(checked), flush=True)
    call("leanchecker", "Paired")
    print("Kernel replay passed.", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_build_directory", type=Path)
    run(p.parse_args().new_build_directory)

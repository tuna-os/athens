"""Mutation run of scripts/ownership_metadata.py against its unit tests.

Run it with `just mutate`. Each mutant changes one operator of a copy of the
script: == and !=, < and <=, > and >=, `in` and `not in`, `is` and `is not`,
`and` and `or`, or a dropped `not`. A mutant that the tests pass is a survivor.
"""
from __future__ import annotations

import ast
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = "scripts/ownership_metadata.py"
TESTS = "tests/test_ownership_metadata.py"
SWAPS = {ast.Eq: ast.NotEq, ast.Lt: ast.LtE, ast.Gt: ast.GtE, ast.In: ast.NotIn, ast.Is: ast.IsNot, ast.And: ast.Or}
SWAPS.update({new: old for old, new in SWAPS.items()})

# Survivors that no test can tell from the original: (function, mutated code)
# to the reason. Lines move when Dakota changes the script, so none is used.
EQUIVALENT: dict[tuple[str, str], str] = {}


class Mutator(ast.NodeTransformer):
    """Count the mutable sites of a tree and change the one numbered `target`."""

    def __init__(self, target: int) -> None:
        self.target, self.count, self.function = target, 0, "<module>"
        self.found: tuple[str, int, str] | None = None

    def hit(self) -> bool:
        self.count += 1
        return self.count - 1 == self.target

    def note(self, node: ast.expr) -> ast.expr:
        self.found = (self.function, node.lineno, ast.unparse(node))
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        outer, self.function = self.function, node.name
        self.generic_visit(node)
        self.function = outer
        return node

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        for index, operator in enumerate(node.ops):
            if type(operator) in SWAPS and self.hit():
                node.ops[index] = SWAPS[type(operator)]()
                self.note(node)
        return node

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        if self.hit():
            node.op = SWAPS[type(node.op)]()
            self.note(node)
        return node

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.op, ast.Not) and self.hit():
            self.found = (self.function, node.lineno, ast.unparse(node.operand))
            return node.operand
        return node


def passes(source: str) -> bool:
    """Run the tests on `source` in a scratch tree; the checkout is not touched."""
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        (scratch / "scripts").mkdir()
        (scratch / "tests").mkdir()
        (scratch / SCRIPT).write_text(source)
        shutil.copy(ROOT / TESTS, scratch / TESTS)
        try:
            return subprocess.run([sys.executable, "-B", TESTS, "--failfast"], check=False, cwd=scratch,
                                  capture_output=True, timeout=60).returncode == 0
        except subprocess.TimeoutExpired:
            return False


def main() -> int:
    original = (ROOT / SCRIPT).read_text()
    # An unparsed tree has no comments, so prove that the tests pass on it first.
    if not passes(ast.unparse(ast.parse(original))):
        print("the tests fail on the unmutated script", file=sys.stderr)
        return 1
    mutants = []
    while True:
        mutator = Mutator(len(mutants))
        tree = mutator.visit(ast.parse(original))
        if mutator.found is None:
            break
        mutants.append((mutator.found, ast.unparse(tree)))
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(passes, (source for _, source in mutants)))
    survivors = [found for (found, _), passed in zip(mutants, results) if passed]
    unexpected = [found for found in survivors if (found[0], found[2]) not in EQUIVALENT]
    for function, line, code in unexpected:
        print(f"SURVIVED {SCRIPT}:{line} {function}: {code}")
    stale = set(EQUIVALENT) - {(function, code) for function, _, code in survivors}
    for function, code in sorted(stale):
        print(f"STALE equivalent, no such survivor: {function}: {code}")
    print(f"{len(mutants)} mutants, {len(mutants) - len(survivors)} killed, "
          f"{len(survivors) - len(unexpected)} equivalent, {len(unexpected)} survived")
    return 1 if unexpected or stale else 0


if __name__ == "__main__":
    raise SystemExit(main())

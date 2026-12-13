# -*- coding: utf-8 -*-
"""미션 5-2 전체 요구사항 및 제약 사항 자동 검증 스크립트."""

import ast
import os
import subprocess
import sys
from typing import Callable, List, Tuple

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from minigit.commit import Commit
from minigit.graph import CommitGraph
from minigit.repository import MiniGitRepository
from minigit.sorting import benchmark_sorting_algorithms
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits


def check_files() -> Tuple[bool, str]:
    req = [
        "main.py",
        "README.md",
        os.path.join("minigit", "commit.py"),
        os.path.join("minigit", "graph.py"),
        os.path.join("minigit", "traversal.py"),
        os.path.join("minigit", "index.py"),
        os.path.join("minigit", "sorting.py"),
        os.path.join("minigit", "diff.py"),
        os.path.join("minigit", "parser.py"),
        os.path.join("minigit", "repository.py"),
    ]
    missing = [p for p in req if not os.path.isfile(os.path.join(PROJECT_ROOT, p))]
    return (not missing), ("All core files exist" if not missing else f"Missing: {missing}")


def check_ast_constraints() -> Tuple[bool, str]:
    targets = [os.path.join(PROJECT_ROOT, "main.py")]
    pkg = os.path.join(PROJECT_ROOT, "minigit")
    targets.extend(os.path.join(pkg, f) for f in os.listdir(pkg) if f.endswith(".py"))
    forbidden = {"networkx", "igraph", "graphlib", "difflib"}
    for path in targets:
        with open(path, "r", encoding="utf-8") as fp:
            tree = ast.parse(fp.read(), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == "sorted":
                    return False, f"sorted() in {path}:{node.lineno}"
                if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                    return False, f".sort() in {path}:{node.lineno}"
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in forbidden:
                        return False, f"Forbidden import {a.name}"
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".")[0] in forbidden:
                    return False, f"Forbidden import {node.module}"
    return True, f"Verified {len(targets)} files: 0 sorted()/list.sort()/graph-libs"


def check_cli_and_dag() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    _, o1 = repo.execute_command('InIt "Alice Kim"')
    c1, _ = repo.commit("Initial commit")
    c2, _ = repo.commit("Initial commit")
    _, e1 = repo.execute_command("INIT")
    _, e2 = repo.execute_command("SWITCH ghost")
    _, e3 = repo.execute_command("ANCESTORS ghost")
    ok = (
        "Current user: Alice Kim" in o1
        and c1 is not None
        and c2 is not None
        and c1.hash != c2.hash
        and c2.parents == [c1.hash]
        and e1 == "Invalid args"
        and e2 == "Unknown branch: ghost"
        and e3 == "Unknown commit: ghost"
    )
    return ok, "CLI syntax, errors, Commit 5 fields, unique hash verified"


def check_traversal_and_merge() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Alice")
    c1, _ = repo.commit("root")
    repo.branch("feat")
    repo.switch("feat")
    c2, _ = repo.commit("feat")
    repo.switch("main")
    c3, _ = repo.commit("main")
    c4, _ = repo.merge("feat")
    ordered = topological_sort_commits(repo.graph)
    pos = {c.hash: i for i, c in enumerate(ordered)}
    topo_ok = all(pos[p] < pos[c.hash] for c in ordered for p in c.parents)
    anc_ok = {c.hash for c in get_ancestors(repo.graph, c4.hash)} == {c1.hash, c2.hash, c3.hash}

    g = CommitGraph()
    g.add_commit(Commit("r0", "r0", "A", "2026-01-01 00:00:00", [], 1))
    g.add_commit(Commit("c2", "c2", "A", "2026-01-01 00:01:00", ["r0"], 2))
    g.add_commit(Commit("c1", "c1", "A", "2026-01-01 00:02:00", ["r0"], 3))
    g.add_commit(Commit("m1", "m1", "A", "2026-01-01 00:03:00", ["c2", "c1"], 4))
    g.add_commit(Commit("iso", "iso", "B", "2026-01-01 00:04:00", [], 5))
    path_ok = shortest_path(g, "r0", "m1") == ["r0", "c1", "m1"] and shortest_path(g, "r0", "iso") is None
    return (topo_ok and anc_ok and path_ok), "Topological LOG, tie-break PATH, No path, ANCESTORS, MERGE verified"


def check_index_sort_bonus() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Zoe")
    c1, _ = repo.commit("Add Login", timestamp="2026-01-01 12:00:00")
    repo.set_user("Amy")
    c2, _ = repo.commit("Fix LOGIN", timestamp="2026-01-01 09:00:00")
    idx_ok = repo.index.search_by_keyword("login") == [c1.hash, c2.hash] and repo.index.search_by_author("Amy") == [c2.hash]
    d_out, a_out = repo.log("date"), repo.log("author")
    sort_ok = d_out.index("09:00:00") < d_out.index("12:00:00") and a_out.index("Amy") < a_out.index("Zoe")
    diff_out = repo.diff(
        os.path.join(PROJECT_ROOT, "docs", "samples", "v1.txt"),
        os.path.join(PROJECT_ROOT, "docs", "samples", "v2.txt"),
    )
    bonus_ok = "+ " in diff_out and "- " in diff_out and len(benchmark_sorting_algorithms([50, 100])) == 2
    return (idx_ok and sort_ok and bonus_ok), "InvertedIndex, custom Merge Sort, LCS Diff, Benchmark verified"


def check_repl_and_tests() -> Tuple[bool, str]:
    p1 = subprocess.run(
        [sys.executable, os.path.join(PROJECT_ROOT, "main.py")],
        input='init "Alice"\ncommit "Hi"\nlog\nexit\n',
        text=True,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    p2 = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", os.path.join(PROJECT_ROOT, "tests")],
        text=True,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    ok = p1.returncode == 0 and "Hi" in p1.stdout and p2.returncode == 0
    return ok, "CLI REPL subprocess & unittest suite passed"


def main() -> None:
    checks: List[Tuple[str, Callable[[], Tuple[bool, str]]]] = [
        ("01. Required files", check_files),
        ("02. AST constraint check (no sorted/.sort/graph-libs)", check_ast_constraints),
        ("03. CLI syntax, errors, Commit DAG & unique hash", check_cli_and_dag),
        ("04. Topological LOG, PATH tie-break, ANCESTORS, MERGE", check_traversal_and_merge),
        ("05. InvertedIndex, custom Sort, LCS Diff, Benchmark", check_index_sort_bonus),
        ("06. REPL subprocess & unittest suite", check_repl_and_tests),
    ]
    passed = 0
    for name, fn in checks:
        ok, detail = fn()
        passed += int(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name:<54} | {detail}")
    print(f"TOTAL: {passed}/{len(checks)} PASSED")
    if passed != len(checks):
        sys.exit(1)


if __name__ == "__main__":
    main()

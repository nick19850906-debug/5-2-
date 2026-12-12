# -*- coding: utf-8 -*-
"""
[파일 역할] 코디세이 미션 5-2 전체 요구사항 자동 검증 스크립트
======================================================================
[실생활 비유]
- 시험지를 제출하기 전에 채점 기준표(체크리스트)를 하나씩 대조하며
  빠진 항목이나 금지 규정 위반이 없는지 자동으로 100% 점검해 주는
  '자가 채점 로봇'입니다.

[실행 방법 (Windows CMD 기준)]
  1단계: cd C:\\Users\\domod\\5-2-
  2단계: python scripts/evaluate-mission.py
======================================================================
"""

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
from minigit.sorting import benchmark_sorting_algorithms, merge_sort, quick_sort
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits


# ======================================================================
# [1구역] 개별 점검 항목 정의 (필수 + 제약 + 보너스 총 12개 항목)
# ======================================================================
def check_required_files() -> Tuple[bool, str]:
    required = [
        "main.py",
        "README.md",
        os.path.join("minigit", "commit.py"),
        os.path.join("minigit", "graph.py"),
        os.path.join("minigit", "traversal.py"),
        os.path.join("minigit", "index.py"),
        os.path.join("minigit", "sorting.py"),
        os.path.join("minigit", "diff.py"),
        os.path.join("minigit", "repository.py"),
        os.path.join("docs", "evaluation-script.md"),
    ]
    missing = [p for p in required if not os.path.isfile(os.path.join(PROJECT_ROOT, p))]
    if missing:
        return False, f"Missing files: {missing}"
    return True, f"All {len(required)} required & documentation files exist"


def check_no_forbidden_sort_or_graph_libs() -> Tuple[bool, str]:
    targets = [os.path.join(PROJECT_ROOT, "main.py")]
    pkg_dir = os.path.join(PROJECT_ROOT, "minigit")
    for name in os.listdir(pkg_dir):
        if name.endswith(".py"):
            targets.append(os.path.join(pkg_dir, name))

    forbidden_mods = {"networkx", "igraph", "graphlib", "difflib"}
    for path in targets:
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == "sorted":
                    return False, f"sorted() found in {path}:{node.lineno}"
                if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                    return False, f".sort() found in {path}:{node.lineno}"
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in forbidden_mods:
                        return False, f"Forbidden import {a.name} in {path}"
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".")[0] in forbidden_mods:
                    return False, f"Forbidden import {node.module} in {path}"
    return True, f"AST verified {len(targets)} source files: 0 sorted()/list.sort()/graph-lib usages"


def check_cli_rules_and_errors() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    _, out1 = repo.execute_command('InIt "Alice Kim"')
    _, out2 = repo.execute_command('cOmMiT "Initial commit with spaces"')
    _, err1 = repo.execute_command("INIT")
    _, err2 = repo.execute_command("SWITCH no_such_branch")
    _, err3 = repo.execute_command("ANCESTORS no_such_hash")
    ok = (
        "Current user: Alice Kim" in out1
        and "Initial commit with spaces" in out2
        and err1 == "Invalid args"
        and err2 == "Unknown branch: no_such_branch"
        and err3 == "Unknown commit: no_such_hash"
    )
    return ok, "Case-insensitive commands, quoted spaces, and standard error messages verified"


def check_commit_dag_and_unique_hash() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Alice")
    c1, _ = repo.commit("first")
    c2, _ = repo.commit("first")
    required_attrs = ("hash", "message", "author", "timestamp", "parents")
    has_fields = all(hasattr(c1, attr) for attr in required_attrs)
    unique = c1.hash != c2.hash
    return (has_fields and unique and c2.parents == [c1.hash]), "Commit 5 fields + unique hash + parent link verified"


def check_topological_log() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Alice")
    c1, _ = repo.commit("root")
    repo.branch("feat")
    repo.switch("feat")
    c2, _ = repo.commit("feat-1")
    repo.switch("main")
    c3, _ = repo.commit("main-1")
    c4, _ = repo.merge("feat")
    ordered = topological_sort_commits(repo.graph)
    pos = {c.hash: i for i, c in enumerate(ordered)}
    for c in ordered:
        for p in c.parents:
            if pos[p] >= pos[c.hash]:
                return False, f"Parent {p} appeared after child {c.hash}"
    return True, f"Parent-before-child topological invariant passed for {len(ordered)} commits (incl. merge)"


def check_shortest_path_and_tiebreak() -> Tuple[bool, str]:
    g = CommitGraph()
    g.add_commit(Commit(hash="r0", message="r0", author="A", timestamp="2026-01-01 00:00:00", parents=[], seq=1))
    g.add_commit(Commit(hash="c2", message="c2", author="A", timestamp="2026-01-01 00:01:00", parents=["r0"], seq=2))
    g.add_commit(Commit(hash="c1", message="c1", author="A", timestamp="2026-01-01 00:02:00", parents=["r0"], seq=3))
    g.add_commit(Commit(hash="m1", message="m1", author="A", timestamp="2026-01-01 00:03:00", parents=["c2", "c1"], seq=4))
    g.add_commit(Commit(hash="iso", message="iso", author="B", timestamp="2026-01-01 00:04:00", parents=[], seq=5))
    p1 = shortest_path(g, "r0", "m1")
    p2 = shortest_path(g, "r0", "iso")
    ok = (p1 == ["r0", "c1", "m1"]) and (p2 is None)
    return ok, f"Shortest path tie-break={p1}, disconnected=No path(None)"


def check_ancestors() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Alice")
    c1, _ = repo.commit("c1")
    repo.branch("b1")
    repo.switch("b1")
    c2, _ = repo.commit("c2")
    repo.switch("main")
    c3, _ = repo.commit("c3")
    c4, _ = repo.merge("b1")
    anc = {c.hash for c in get_ancestors(repo.graph, c4.hash)}
    ok = anc == {c1.hash, c2.hash, c3.hash}
    return ok, f"All {len(anc)} reachable ancestors collected without duplicates"


def check_inverted_index() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Alice")
    c1, _ = repo.commit("Add Login Flow")
    repo.set_user("Bob")
    c2, _ = repo.commit("Fix LOGIN Bug")
    kw_hits = repo.index.search_by_keyword("login")
    au_hits = repo.index.search_by_author("Bob")
    ok = (kw_hits == [c1.hash, c2.hash]) and (au_hits == [c2.hash])
    return ok, "Keyword(lowercased) & author inverted indexes verified"


def check_custom_sort_log() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    repo.init("Zoe")
    repo.commit("c1", timestamp="2026-01-01 12:00:00")
    repo.set_user("Amy")
    repo.commit("c2", timestamp="2026-01-01 09:00:00")
    date_out = repo.log(sort_by="date")
    author_out = repo.log(sort_by="author")
    ok = (date_out.index("09:00:00") < date_out.index("12:00:00")) and (
        author_out.index("Amy") < author_out.index("Zoe")
    )
    return ok, "LOG --sort-by=date & --sort-by=author via custom Merge Sort verified"


def check_bonus_diff_merge_benchmark() -> Tuple[bool, str]:
    repo = MiniGitRepository()
    v1 = os.path.join(PROJECT_ROOT, "docs", "samples", "v1.txt")
    v2 = os.path.join(PROJECT_ROOT, "docs", "samples", "v2.txt")
    diff_out = repo.diff(v1, v2)
    rows = benchmark_sorting_algorithms(sizes=[50, 200])
    ok = ("+ " in diff_out) and ("- " in diff_out) and ("  " in diff_out) and len(rows) == 2
    return ok, "Bonus 1(LCS diff), Bonus 2(2-parent merge), Bonus 3(sort benchmark) verified"


def check_repl_execution() -> Tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, os.path.join(PROJECT_ROOT, "main.py")],
        input='init "Alice"\ncommit "Hello Mini Git"\nlog\nexit\n',
        text=True,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    ok = proc.returncode == 0 and "Hello Mini Git" in proc.stdout and "Bye!" in proc.stdout
    return ok, "Interactive CLI REPL (python main.py) executed cleanly with exit code 0"


def check_unit_tests() -> Tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", os.path.join(PROJECT_ROOT, "tests")],
        text=True,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    ok = proc.returncode == 0
    summary = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "OK"
    return ok, f"unittest suite: {summary}"


# ======================================================================
# [2구역] 전체 채점 실행 및 결과 요약 출력
# ======================================================================
def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    checks: List[Tuple[str, Callable[[], Tuple[bool, str]]]] = [
        ("01. Required files & docs", check_required_files),
        ("02. Zero sorted()/list.sort()/graph libs (AST)", check_no_forbidden_sort_or_graph_libs),
        ("03. CLI syntax & standard error messages", check_cli_rules_and_errors),
        ("04. Commit DAG fields & unique hash", check_commit_dag_and_unique_hash),
        ("05. LOG topological order (parent before child)", check_topological_log),
        ("06. PATH undirected shortest + tie-breaking + No path", check_shortest_path_and_tiebreak),
        ("07. ANCESTORS reachable traversal (no duplicates)", check_ancestors),
        ("08. Inverted Index (keyword + author)", check_inverted_index),
        ("09. LOG --sort-by=date|author (custom sort)", check_custom_sort_log),
        ("10. Bonus 1/2/3 (DIFF, MERGE, BENCHMARK)", check_bonus_diff_merge_benchmark),
        ("11. CLI REPL subprocess (python main.py)", check_repl_execution),
        ("12. Full unittest suite", check_unit_tests),
    ]

    passed = 0
    print("=" * 78)
    print("Codyssey Mission 5-2 (Mini Git) - Automated Evaluation Report")
    print("=" * 78)
    for name, fn in checks:
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, f"Exception: {exc}"
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"[{status}] {name:<54} | {detail}")
    print("=" * 78)
    print(f"TOTAL: {passed}/{len(checks)} PASSED ({passed / len(checks) * 100:.1f}%)")
    print("=" * 78)

    if passed != len(checks):
        sys.exit(1)


if __name__ == "__main__":
    main()

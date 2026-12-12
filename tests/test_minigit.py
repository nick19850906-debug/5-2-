# -*- coding: utf-8 -*-
"""
[파일 역할] Mini Git 전수 자동화 테스트 스위트 (unittest)
======================================================================
[실행 방법 (Windows CMD 기준)]
  1단계: cd C:\\Users\\domod\\5-2-
  2단계: python -m unittest discover -s tests -v
======================================================================
"""

import ast
import os
import subprocess
import sys
import tempfile
import unittest

from minigit.commit import Commit
from minigit.diff import diff_lines
from minigit.graph import CommitGraph
from minigit.repository import MiniGitRepository, parse_command_line
from minigit.sorting import (
    benchmark_sorting_algorithms,
    insertion_sort,
    merge_sort,
    quick_sort,
)
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ======================================================================
# [1구역] 제약 사항 정적 검사 (sorted / list.sort / 금지 라이브러리 차단 검증)
# ======================================================================
class TestConstraintsCompliance(unittest.TestCase):
    """AST(추상 구문 트리)로 프로젝트 코드를 분석해 금지된 API 사용이 0건임을 보장합니다."""

    def test_no_builtin_sort_or_forbidden_libs(self) -> None:
        target_files = [os.path.join(PROJECT_ROOT, "main.py")]
        minigit_dir = os.path.join(PROJECT_ROOT, "minigit")
        for fname in os.listdir(minigit_dir):
            if fname.endswith(".py"):
                target_files.append(os.path.join(minigit_dir, fname))

        forbidden_imports = {"networkx", "igraph", "graphlib", "difflib"}

        for path in target_files:
            with open(path, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=path)

            for node in ast.walk(tree):
                # 1) sorted(...) 호출 금지
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id == "sorted":
                        self.fail(f"Forbidden builtin sorted() found in {path}:{node.lineno}")
                    # 2) *.sort(...) 호출 금지
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                        self.fail(f"Forbidden .sort() call found in {path}:{node.lineno}")
                # 3) 그래프 전용 라이브러리 등 import 금지
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, forbidden_imports, f"Forbidden import {top} in {path}")
                if isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, forbidden_imports, f"Forbidden import {top} in {path}")


# ======================================================================
# [2구역] CLI 파싱 및 표준 에러 메시지 테스트
# ======================================================================
class TestCliParsingAndErrors(unittest.TestCase):
    """명령어 대소문자 무시, 공백 따옴표 처리, 표준 에러 메시지를 검증합니다."""

    def test_parse_quotes_and_options(self) -> None:
        self.assertEqual(parse_command_line('commit "Add login feature"'), ["commit", "Add login feature"])
        self.assertEqual(parse_command_line('SEARCH --author="Alice Kim"'), ["SEARCH", "--author=Alice Kim"])
        self.assertEqual(parse_command_line(r'diff docs\samples\v1.txt docs\samples\v2.txt'), [
            "diff",
            r"docs\samples\v1.txt",
            r"docs\samples\v2.txt",
        ])
        with self.assertRaises(ValueError):
            parse_command_line('commit "Unclosed quote')

    def test_standard_error_messages(self) -> None:
        repo = MiniGitRepository()
        _, out = repo.execute_command("init")
        self.assertEqual(out, "Invalid args")

        _, out = repo.execute_command('init "Alice"')
        self.assertIn("Initialized repository.", out)
        self.assertIn("Current branch: main", out)
        self.assertIn("Current user: Alice", out)

        _, out = repo.execute_command("SWITCH ghost")
        self.assertEqual(out, "Unknown branch: ghost")

        _, out = repo.execute_command("ANCESTORS deadbeef")
        self.assertEqual(out, "Unknown commit: deadbeef")

        _, out = repo.execute_command("PATH aaa bbb")
        self.assertEqual(out, "Unknown commit: aaa")

        _, out = repo.execute_command("LOG --sort-by=invalid")
        self.assertEqual(out, "Invalid args")

        _, out = repo.execute_command("SEARCH --unknown=foo")
        self.assertEqual(out, "Invalid args")


# ======================================================================
# [3구역] 커밋 그래프(DAG), 위상 정렬, 최단 경로(사전순 Tie-break), 조상 탐색 테스트
# ======================================================================
class TestGraphAndTraversal(unittest.TestCase):
    """DAG 불변식, Kahn 위상 정렬, BFS 최단 경로 및 조상 탐색을 검증합니다."""

    def test_dag_cycle_prevention_and_unique_hash(self) -> None:
        graph = CommitGraph()
        c1 = Commit(hash="h00001", message="root", author="Alice", timestamp="2026-01-01 00:00:00", parents=[], seq=1)
        graph.add_commit(c1)

        # 자기 자신을 부모로 삼는 사이클 차단
        self_cycle = Commit(hash="h00002", message="bad", author="Alice", timestamp="2026-01-01 00:01:00", parents=["h00002"], seq=2)
        with self.assertRaises(ValueError):
            graph.add_commit(self_cycle)

        # 동일 해시 중복 차단
        dup = Commit(hash="h00001", message="dup", author="Alice", timestamp="2026-01-01 00:02:00", parents=[], seq=3)
        with self.assertRaises(ValueError):
            graph.add_commit(dup)

        # 연속 동일 메시지 커밋 시에도 세션 내 해시 100% 유일 보장
        repo = MiniGitRepository()
        repo.init("Alice")
        hashes = set()
        for _ in range(50):
            c, _ = repo.commit("same message")
            self.assertIsNotNone(c)
            hashes.add(c.hash)
        self.assertEqual(len(hashes), 50)

    def test_topological_log_parent_always_before_child(self) -> None:
        repo = MiniGitRepository()
        repo.init("Alice")
        c1, _ = repo.commit("Initial commit", timestamp="2026-01-15 09:00:00")
        repo.branch("feature")
        repo.switch("feature")
        c2, _ = repo.commit("Add login feature", timestamp="2026-01-15 09:15:00")
        repo.switch("main")
        c3, _ = repo.commit("Add payment feature", timestamp="2026-01-15 09:30:00")
        c4, _ = repo.merge("feature", timestamp="2026-01-15 09:45:00")

        ordered = topological_sort_commits(repo.graph)
        pos = {c.hash: idx for idx, c in enumerate(ordered)}

        # 모든 커밋에 대해 "모든 부모의 위치 < 자식의 위치" 성립 검증
        for c in ordered:
            for p in c.parents:
                self.assertLess(pos[p], pos[c.hash], f"Parent {p} must appear before child {c.hash}")

        self.assertEqual(pos[c1.hash], 0)
        self.assertEqual(pos[c4.hash], 3)

    def test_shortest_path_tie_breaking_and_no_path(self) -> None:
        graph = CommitGraph()
        # 다이아몬드 구조:
        #       s
        #      / \
        #    b0   a0
        #      \ /
        #       t
        # 최단 경로 후보: "s->a0->t" vs "s->b0->t" -> 사전순 최소 "s->a0->t" 선택 필수!
        graph.add_commit(Commit(hash="s", message="s", author="A", timestamp="2026-01-01 00:00:00", parents=[], seq=1))
        graph.add_commit(Commit(hash="b0", message="b0", author="A", timestamp="2026-01-01 00:01:00", parents=["s"], seq=2))
        graph.add_commit(Commit(hash="a0", message="a0", author="A", timestamp="2026-01-01 00:02:00", parents=["s"], seq=3))
        graph.add_commit(Commit(hash="t", message="t", author="A", timestamp="2026-01-01 00:03:00", parents=["b0", "a0"], seq=4))
        # 연결되지 않은 고립 컴포넌트 노드
        graph.add_commit(Commit(hash="island", message="isolated", author="B", timestamp="2026-01-01 00:04:00", parents=[], seq=5))

        self.assertEqual(shortest_path(graph, "s", "t"), ["s", "a0", "t"])
        self.assertEqual(shortest_path(graph, "b0", "a0"), ["b0", "s", "a0"])  # "b0->s->a0" < "b0->t->a0"
        self.assertEqual(shortest_path(graph, "s", "s"), ["s"])
        self.assertIsNone(shortest_path(graph, "s", "island"))

    def test_ancestors_diamond_merge_no_duplicates(self) -> None:
        repo = MiniGitRepository()
        repo.init("Alice")
        c1, _ = repo.commit("Root")
        repo.branch("feat")
        repo.switch("feat")
        c2, _ = repo.commit("Feat work")
        repo.switch("main")
        c3, _ = repo.commit("Main work")
        c4, _ = repo.merge("feat")

        anc = get_ancestors(repo.graph, c4.hash)
        anc_hashes = [c.hash for c in anc]
        self.assertEqual(set(anc_hashes), {c1.hash, c2.hash, c3.hash})
        self.assertEqual(len(anc_hashes), 3)  # 중복 없이 정확히 3개
        self.assertEqual(get_ancestors(repo.graph, c1.hash), [])


# ======================================================================
# [4구역] 역색인(Inverted Index) 및 직접 구현 정렬 알고리즘 테스트
# ======================================================================
class TestInvertedIndexAndSorting(unittest.TestCase):
    """역색인 2종 검색 및 Merge/Quick/Insertion Sort의 정확성과 안정성을 검증합니다."""

    def test_inverted_index_keyword_and_author(self) -> None:
        repo = MiniGitRepository()
        repo.init("Alice")
        c1, _ = repo.commit("Add Login Feature")
        repo.set_user("Bob")
        c2, _ = repo.commit("Fix login bug")
        c3, _ = repo.commit("Update payment gateway")

        # 키워드 역색인 내부 구조 직접 확인
        self.assertIn("login", repo.index.keyword_index)
        self.assertEqual(repo.index.search_by_keyword("LOGIN"), [c1.hash, c2.hash])
        self.assertEqual(repo.index.search_by_keyword("login bug"), [c2.hash])
        self.assertEqual(repo.index.search_by_author("Bob"), [c2.hash, c3.hash])

        _, out = repo.execute_command('SEARCH --author="Alice"')
        self.assertIn("Found 1 commit:", out)
        self.assertIn(c1.hash, out)

    def test_custom_sorting_algorithms_and_stability(self) -> None:
        # 안정 정렬 검증: 같은 키(1)를 가진 원소들의 원래 순서(a, b, c) 유지 확인
        data = [(2, "x"), (1, "a"), (3, "y"), (1, "b"), (2, "z"), (1, "c")]
        ms = merge_sort(data, key=lambda x: x[0])
        ins = insertion_sort(data, key=lambda x: x[0])
        qs = quick_sort(data, key=lambda x: x[0])

        expected_stable = [(1, "a"), (1, "b"), (1, "c"), (2, "x"), (2, "z"), (3, "y")]
        self.assertEqual(ms, expected_stable)
        self.assertEqual(ins, expected_stable)
        self.assertEqual([x[0] for x in qs], [1, 1, 1, 2, 2, 3])

        # LOG --sort-by=date / author 확인
        repo = MiniGitRepository()
        repo.init("Charlie")
        repo.commit("Third author", timestamp="2026-01-15 10:00:00")
        repo.set_user("Alice")
        repo.commit("First author", timestamp="2026-01-15 08:00:00")
        repo.set_user("Bob")
        repo.commit("Second author", timestamp="2026-01-15 09:00:00")

        by_date = repo.log(sort_by="date")
        self.assertLess(by_date.index("08:00:00"), by_date.index("09:00:00"))
        self.assertLess(by_date.index("09:00:00"), by_date.index("10:00:00"))

        by_author = repo.log(sort_by="author")
        self.assertLess(by_author.index("Alice"), by_author.index("Bob"))
        self.assertLess(by_author.index("Bob"), by_author.index("Charlie"))


# ======================================================================
# [5구역] 보너스 과제 3종 (Diff / Merge / Benchmark) 및 REPL 통합 테스트
# ======================================================================
class TestBonusAndReplEndToEnd(unittest.TestCase):
    """보너스 기능 3종과 실제 `python main.py` 프로세스 실행을 검증합니다."""

    def test_bonus_diff_lcs(self) -> None:
        entries = diff_lines(["a", "b", "c"], ["a", "x", "c", "d"])
        tags = [(e.tag, e.line) for e in entries]
        self.assertIn((" ", "a"), tags)
        self.assertIn(("-", "b"), tags)
        self.assertIn(("+", "x"), tags)
        self.assertIn((" ", "c"), tags)
        self.assertIn(("+", "d"), tags)

        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = os.path.join(tmpdir, "a.txt")
            f2 = os.path.join(tmpdir, "b.txt")
            with open(f1, "w", encoding="utf-8") as fp:
                fp.write("line1\nold\nline3\n")
            with open(f2, "w", encoding="utf-8") as fp:
                fp.write("line1\nnew\nline3\n")

            repo = MiniGitRepository()
            _, out = repo.execute_command(f'DIFF "{f1}" "{f2}"')
            self.assertIn("- old", out)
            self.assertIn("+ new", out)
            self.assertIn("  line1", out)

    def test_bonus_benchmark(self) -> None:
        rows = benchmark_sorting_algorithms(sizes=[50, 200])
        self.assertEqual(len(rows), 2)
        self.assertGreaterEqual(rows[0]["merge_ms"], 0.0)
        self.assertGreaterEqual(rows[0]["quick_ms"], 0.0)
        self.assertIsNotNone(rows[0]["insertion_ms"])

    def test_repl_subprocess_flow(self) -> None:
        script = "\n".join(
            [
                'init "Alice"',
                'commit "Initial commit"',
                "branch feature",
                "switch feature",
                'commit "Add login feature"',
                "switch main",
                'commit "Add payment feature"',
                "merge feature",
                "log",
                'search "login"',
                "log --sort-by=author",
                "quit",
            ]
        ) + "\n"

        proc = subprocess.run(
            [sys.executable, os.path.join(PROJECT_ROOT, "main.py")],
            input=script,
            text=True,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("mini-git>", proc.stdout)
        self.assertIn("Initialized repository.", proc.stdout)
        self.assertIn("Merge branch 'feature' into main", proc.stdout)
        self.assertIn("Found 1 commit:", proc.stdout)
        self.assertIn("Bye!", proc.stdout)


if __name__ == "__main__":
    unittest.main()

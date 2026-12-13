# -*- coding: utf-8 -*-
"""Mini Git 전수 단위 테스트 (필수 + 보너스 + AST 금지 API 검사 + REPL E2E)."""

import ast
import os
import subprocess
import sys
import tempfile
import unittest

from minigit.commit import Commit
from minigit.diff import diff_lines
from minigit.graph import CommitGraph
from minigit.parser import parse_command_line
from minigit.repository import MiniGitRepository
from minigit.sorting import benchmark_sorting_algorithms, insertion_sort, merge_sort, quick_sort
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestConstraints(unittest.TestCase):
    """AST 분석으로 sorted(), list.sort(), 금지 라이브러리 미사용을 검증한다."""

    def test_no_builtin_sort_or_graph_libs(self) -> None:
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
                        self.fail(f"sorted() found in {path}:{node.lineno}")
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                        self.fail(f".sort() found in {path}:{node.lineno}")
                if isinstance(node, ast.Import):
                    for a in node.names:
                        self.assertNotIn(a.name.split(".")[0], forbidden)
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], forbidden)


class TestMiniGitCore(unittest.TestCase):
    """CLI 파싱, DAG 그래프, 탐색, 역색인, 직접 정렬, 보너스 3종 검증."""

    def test_cli_parsing_and_errors(self) -> None:
        self.assertEqual(parse_command_line('commit "Add login feature"'), ["commit", "Add login feature"])
        self.assertEqual(parse_command_line('SEARCH --author="Alice Kim"'), ["SEARCH", "--author=Alice Kim"])
        with self.assertRaises(ValueError):
            parse_command_line('commit "Unclosed')

        repo = MiniGitRepository()
        self.assertEqual(repo.execute_command("init")[1], "Invalid args")
        self.assertIn("Current user: Alice", repo.execute_command('InIt "Alice"')[1])
        self.assertEqual(repo.execute_command("SWITCH ghost")[1], "Unknown branch: ghost")
        self.assertEqual(repo.execute_command("ANCESTORS bad")[1], "Unknown commit: bad")
        self.assertEqual(repo.execute_command("LOG --sort-by=bad")[1], "Invalid args")

    def test_dag_unique_hash_and_cycle_guard(self) -> None:
        g = CommitGraph()
        g.add_commit(Commit("h1", "root", "Alice", "2026-01-01 00:00:00", [], 1))
        with self.assertRaises(ValueError):
            g.add_commit(Commit("h2", "cycle", "Alice", "2026-01-01 00:01:00", ["h2"], 2))
        with self.assertRaises(ValueError):
            g.add_commit(Commit("h1", "dup", "Alice", "2026-01-01 00:02:00", [], 3))

        repo = MiniGitRepository()
        repo.init("Alice")
        hashes = {repo.commit("same")[0].hash for _ in range(30)}
        self.assertEqual(len(hashes), 30)

    def test_topological_log_and_ancestors_with_merge(self) -> None:
        repo = MiniGitRepository()
        repo.init("Alice")
        c1, _ = repo.commit("Init", timestamp="2026-01-15 09:00:00")
        repo.branch("feat")
        repo.switch("feat")
        c2, _ = repo.commit("Feat", timestamp="2026-01-15 09:15:00")
        repo.switch("main")
        c3, _ = repo.commit("Main", timestamp="2026-01-15 09:30:00")
        c4, _ = repo.merge("feat", timestamp="2026-01-15 09:45:00")

        ordered = topological_sort_commits(repo.graph)
        pos = {c.hash: i for i, c in enumerate(ordered)}
        for c in ordered:
            for p in c.parents:
                self.assertLess(pos[p], pos[c.hash])

        anc = [c.hash for c in get_ancestors(repo.graph, c4.hash)]
        self.assertEqual(set(anc), {c1.hash, c2.hash, c3.hash})
        self.assertEqual(len(anc), 3)

    def test_shortest_path_tie_breaking_and_no_path(self) -> None:
        g = CommitGraph()
        g.add_commit(Commit("s", "s", "A", "2026-01-01 00:00:00", [], 1))
        g.add_commit(Commit("b0", "b0", "A", "2026-01-01 00:01:00", ["s"], 2))
        g.add_commit(Commit("a0", "a0", "A", "2026-01-01 00:02:00", ["s"], 3))
        g.add_commit(Commit("t", "t", "A", "2026-01-01 00:03:00", ["b0", "a0"], 4))
        g.add_commit(Commit("iso", "iso", "B", "2026-01-01 00:04:00", [], 5))

        self.assertEqual(shortest_path(g, "s", "t"), ["s", "a0", "t"])
        self.assertIsNone(shortest_path(g, "s", "iso"))

    def test_inverted_index_and_custom_sorting(self) -> None:
        repo = MiniGitRepository()
        repo.init("Charlie")
        c1, _ = repo.commit("Add Login Flow", timestamp="2026-01-15 10:00:00")
        repo.set_user("Alice")
        c2, _ = repo.commit("Fix login bug", timestamp="2026-01-15 08:00:00")

        self.assertEqual(repo.index.search_by_keyword("LOGIN"), [c1.hash, c2.hash])
        self.assertEqual(repo.index.search_by_keyword("login bug"), [c2.hash])
        self.assertEqual(repo.index.search_by_author("Alice"), [c2.hash])

        data = [(2, "x"), (1, "a"), (1, "b"), (2, "y")]
        self.assertEqual(merge_sort(data, key=lambda x: x[0]), [(1, "a"), (1, "b"), (2, "x"), (2, "y")])
        self.assertEqual(insertion_sort(data, key=lambda x: x[0]), [(1, "a"), (1, "b"), (2, "x"), (2, "y")])
        self.assertEqual([x[0] for x in quick_sort(data, key=lambda x: x[0])], [1, 1, 2, 2])

        by_date = repo.log(sort_by="date")
        self.assertLess(by_date.index("08:00:00"), by_date.index("10:00:00"))
        by_author = repo.log(sort_by="author")
        self.assertLess(by_author.index("Alice"), by_author.index("Charlie"))

    def test_bonus_diff_benchmark_and_repl(self) -> None:
        tags = [(e.tag, e.line) for e in diff_lines(["a", "b", "c"], ["a", "x", "c"])]
        self.assertEqual(tags, [(" ", "a"), ("-", "b"), ("+", "x"), (" ", "c")])
        self.assertEqual(len(benchmark_sorting_algorithms([50, 150])), 2)

        with tempfile.TemporaryDirectory() as tmp:
            f1, f2 = os.path.join(tmp, "1.txt"), os.path.join(tmp, "2.txt")
            with open(f1, "w", encoding="utf-8") as fp:
                fp.write("a\nb\n")
            with open(f2, "w", encoding="utf-8") as fp:
                fp.write("a\nc\n")
            repo = MiniGitRepository()
            self.assertIn("+ c", repo.diff(f1, f2))

        proc = subprocess.run(
            [sys.executable, os.path.join(PROJECT_ROOT, "main.py")],
            input='init "Alice"\ncommit "Hello"\nlog\nquit\n',
            text=True,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Hello", proc.stdout)
        self.assertIn("Bye!", proc.stdout)


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Mini Git 저장소 상태 관리(브랜치/HEAD/사용자) 및 CLI 명령어 실행 엔진."""

import os
from typing import Dict, List, Optional, Tuple

from minigit.commit import Commit, generate_unique_hash, now_timestamp
from minigit.diff import diff_files
from minigit.graph import CommitGraph
from minigit.index import InvertedIndex
from minigit.parser import parse_command_line
from minigit.sorting import benchmark_sorting_algorithms, merge_sort
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits


class MiniGitRepository:
    """메모리 기반 Mini Git 저장소 파사드."""

    def __init__(self) -> None:
        self.initialized: bool = False
        self.current_user: Optional[str] = None
        self.current_branch: Optional[str] = None
        self.branches: Dict[str, Optional[str]] = {}
        self.graph: CommitGraph = CommitGraph()
        self.index: InvertedIndex = InvertedIndex()

    def head_commit_hash(self) -> Optional[str]:
        """현재 HEAD 브랜치가 가리키는 최신 커밋 해시를 반환한다."""
        if not self.initialized or self.current_branch is None:
            return None
        return self.branches.get(self.current_branch)

    def _branches_at(self, commit_hash: str) -> List[str]:
        return merge_sort([b for b, h in self.branches.items() if h == commit_hash])

    def _format_commit(self, commit: Commit, show_branch: bool = True) -> str:
        header = f"commit {commit.hash} ({commit.author}, {commit.timestamp})"
        if show_branch:
            pointing = self._branches_at(commit.hash)
            label = ", ".join(pointing) if pointing else commit.branch
            header += f" [{label}]"
        if commit.is_merge_commit():
            header += f" (merge: {' + '.join(commit.parents)})"
        return f"{header}\n{commit.message}"

    def init(self, user_name: str) -> str:
        """저장소를 초기화하고 main 브랜치, HEAD, 현재 사용자를 설정한다."""
        user = user_name.strip()
        if not user:
            return "Invalid args"
        self.initialized = True
        self.current_user = user
        self.current_branch = "main"
        self.branches = {"main": None}
        self.graph = CommitGraph()
        self.index = InvertedIndex()
        return f"Initialized repository.\nCurrent branch: main\nCurrent user: {user}"

    def set_user(self, user_name: str) -> str:
        """현재 커밋 작성자를 변경한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        user = user_name.strip()
        if not user:
            return "Invalid args"
        self.current_user = user
        return f"Current user: {user}"

    def branch(self, branch_name: str) -> str:
        """현재 HEAD 커밋을 가리키는 새 브랜치를 생성한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        name = branch_name.strip()
        if not name:
            return "Invalid args"
        if name in self.branches:
            return f"Branch already exists: {name}"
        self.branches[name] = self.head_commit_hash()
        return f"Created branch: {name}"

    def switch(self, branch_name: str) -> str:
        """HEAD를 지정한 브랜치로 전환한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        name = branch_name.strip()
        if not name:
            return "Invalid args"
        if name not in self.branches:
            return f"Unknown branch: {name}"
        self.current_branch = name
        return f"Switched to branch: {name}"

    def _create_commit(
        self, message: str, parents: List[str], timestamp: Optional[str] = None
    ) -> Commit:
        assert self.current_user is not None and self.current_branch is not None
        ts = timestamp if timestamp is not None else now_timestamp()
        seq = self.graph.next_seq()
        h = generate_unique_hash(
            message, self.current_user, ts, parents, seq, self.graph.existing_hashes()
        )
        commit = Commit(
            hash=h,
            message=message,
            author=self.current_user,
            timestamp=ts,
            parents=parents,
            seq=seq,
            branch=self.current_branch,
        )
        self.graph.add_commit(commit)
        self.branches[self.current_branch] = h
        self.index.index_commit(commit)
        return commit

    def commit(self, message: str, timestamp: Optional[str] = None) -> Tuple[Optional[Commit], str]:
        """현재 HEAD를 부모로 하는 새 커밋을 생성하고 역색인을 갱신한다."""
        if not self.initialized or self.current_branch is None:
            return None, "Repository not initialized. Run: INIT <user_name>"
        msg = message.strip()
        if not msg:
            return None, "Invalid args"
        head = self.head_commit_hash()
        parents = [head] if head is not None else []
        new_commit = self._create_commit(msg, parents, timestamp)
        return new_commit, f"[{self.current_branch} {new_commit.hash}] {msg}"

    def merge(self, target_branch: str, timestamp: Optional[str] = None) -> Tuple[Optional[Commit], str]:
        """보너스 과제 2: 현재 HEAD와 대상 브랜치 HEAD 2개를 부모로 하는 merge commit 생성."""
        if not self.initialized or self.current_branch is None:
            return None, "Repository not initialized. Run: INIT <user_name>"
        target = target_branch.strip()
        if not target:
            return None, "Invalid args"
        if target not in self.branches:
            return None, f"Unknown branch: {target}"
        if target == self.current_branch:
            return None, f"Cannot merge branch into itself: {target}"
        cur_head = self.head_commit_hash()
        tgt_head = self.branches[target]
        if cur_head is None or tgt_head is None:
            return None, "Cannot merge: one of the branches has no commits."
        if cur_head == tgt_head:
            return None, "Already up to date."
        msg = f"Merge branch '{target}' into {self.current_branch}"
        mc = self._create_commit(msg, [cur_head, tgt_head], timestamp)
        return mc, f"[{self.current_branch} {mc.hash}] {msg} (parents: {cur_head}, {tgt_head})"

    def log(self, sort_by: Optional[str] = None) -> str:
        """위상 정렬(기본) 또는 직접 구현한 merge_sort(date/author)로 로그를 출력한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        all_commits = self.graph.all_commits()
        if not all_commits:
            return "No commits yet."
        if sort_by is None:
            ordered = topological_sort_commits(self.graph)
            return "\n".join(self._format_commit(c, True) for c in ordered)
        mode = sort_by.lower()
        if mode == "date":
            ordered = merge_sort(all_commits, key=lambda c: (c.timestamp, c.seq, c.hash))
            return "\n".join(self._format_commit(c, False) for c in ordered)
        if mode == "author":
            ordered = merge_sort(
                all_commits, key=lambda c: (c.author.lower(), c.author, c.timestamp, c.seq, c.hash)
            )
            return "\n".join(self._format_commit(c, False) for c in ordered)
        return "Invalid args"

    def path(self, commit1: str, commit2: str) -> str:
        """두 커밋 사이의 무방향 최단 경로를 출력한다(없으면 No path)."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        if not self.graph.has_commit(commit1):
            return f"Unknown commit: {commit1}"
        if not self.graph.has_commit(commit2):
            return f"Unknown commit: {commit2}"
        res = shortest_path(self.graph, commit1, commit2)
        return "No path" if res is None else f"Path: {' -> '.join(res)}"

    def ancestors(self, commit_hash: str) -> str:
        """해당 커밋에서 도달 가능한 모든 조상 커밋을 출력한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        if not self.graph.has_commit(commit_hash):
            return f"Unknown commit: {commit_hash}"
        anc = get_ancestors(self.graph, commit_hash)
        if not anc:
            return "No ancestors."
        lines = [f"Ancestors of {commit_hash} ({len(anc)}):"]
        lines.extend(f"- {c.hash} ({c.author}, {c.timestamp}): {c.message}" for c in anc)
        return "\n".join(lines)

    def search(self, keyword: Optional[str] = None, author: Optional[str] = None) -> str:
        """역색인을 이용해 키워드 또는 작성자 기준으로 커밋을 검색한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        if author is not None:
            if not author.strip():
                return "Invalid args"
            hits = self.index.search_by_author(author)
        elif keyword is not None:
            if not keyword.strip():
                return "Invalid args"
            hits = self.index.search_by_keyword(keyword)
        else:
            return "Invalid args"

        if not hits:
            return "Found 0 commits."
        noun = "commit" if len(hits) == 1 else "commits"
        lines = [f"Found {len(hits)} {noun}:"]
        for h in hits:
            c = self.graph.get_commit(h)
            if c is not None:
                lines.append(f"- {c.hash}: {c.message} ({c.author}, {c.timestamp})")
        return "\n".join(lines)

    def diff(self, file1: str, file2: str) -> str:
        """보너스 과제 1: 두 텍스트 파일을 LCS DP로 줄 단위 비교한다."""
        if not os.path.isfile(file1):
            return f"File not found: {file1}"
        if not os.path.isfile(file2):
            return f"File not found: {file2}"
        _, formatted = diff_files(file1, file2)
        return formatted

    def benchmark(self, sizes: Optional[List[int]] = None) -> str:
        """보너스 과제 3: 직접 구현한 정렬 알고리즘 3종 실행 시간을 비교한다."""
        rows = benchmark_sorting_algorithms(sizes=sizes)
        lines = [
            f"{'Input N':>8} | {'Merge (ms)':>11} | {'Quick (ms)':>11} | {'Insertion (ms)':>15}",
            "-" * 54,
        ]
        for r in rows:
            ins = f"{r['insertion_ms']:15.3f}" if r["insertion_ms"] is not None else f"{'skipped':>15}"
            lines.append(f"{r['size']:>8} | {r['merge_ms']:>11.3f} | {r['quick_ms']:>11.3f} | {ins}")
        return "\n".join(lines)

    def status(self) -> str:
        """현재 사용자, 브랜치, HEAD, 전체 커밋 수를 출력한다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        lines = [
            f"Current user: {self.current_user}",
            f"Current branch: {self.current_branch}",
            f"HEAD commit: {self.head_commit_hash() or '(none)'}",
            f"Total commits: {len(self.graph.commits)}",
        ]
        for b in merge_sort(list(self.branches.keys())):
            mark = "*" if b == self.current_branch else " "
            lines.append(f"  {mark} {b} -> {self.branches[b] or '(no commits)'}")
        return "\n".join(lines)

    def execute_command(self, line: str) -> Tuple[bool, str]:
        """CLI 한 줄을 파싱·검증·실행하고 (종료여부, 출력문)을 반환한다."""
        stripped = line.strip()
        if not stripped:
            return False, ""
        try:
            tokens = parse_command_line(stripped)
        except ValueError:
            return False, "Invalid args"
        if not tokens:
            return False, ""

        cmd, args = tokens[0].upper(), tokens[1:]
        if cmd in ("EXIT", "QUIT"):
            return (True, "Bye!") if not args else (False, "Invalid args")
        if cmd == "STATUS":
            return (False, self.status()) if not args else (False, "Invalid args")
        if cmd == "INIT":
            return (False, self.init(args[0])) if len(args) == 1 else (False, "Invalid args")
        if cmd == "USER":
            return (False, self.set_user(args[0])) if len(args) == 1 else (False, "Invalid args")
        if cmd == "BRANCH":
            return (False, self.branch(args[0])) if len(args) == 1 else (False, "Invalid args")
        if cmd == "SWITCH":
            return (False, self.switch(args[0])) if len(args) == 1 else (False, "Invalid args")
        if cmd == "COMMIT":
            return (False, self.commit(args[0])[1]) if len(args) == 1 else (False, "Invalid args")
        if cmd == "MERGE":
            return (False, self.merge(args[0])[1]) if len(args) == 1 else (False, "Invalid args")
        if cmd == "LOG":
            if not args:
                return False, self.log()
            if len(args) == 1 and args[0].lower().startswith("--sort-by="):
                val = args[0].split("=", 1)[1].strip()
                if val.lower() in ("date", "author"):
                    return False, self.log(sort_by=val)
            return False, "Invalid args"
        if cmd == "PATH":
            return (False, self.path(args[0], args[1])) if len(args) == 2 else (False, "Invalid args")
        if cmd == "ANCESTORS":
            return (False, self.ancestors(args[0])) if len(args) == 1 else (False, "Invalid args")
        if cmd == "SEARCH":
            if len(args) != 1:
                return False, "Invalid args"
            if args[0].lower().startswith("--author="):
                return False, self.search(author=args[0].split("=", 1)[1])
            if args[0].startswith("--"):
                return False, "Invalid args"
            return False, self.search(keyword=args[0])
        if cmd == "DIFF":
            return (False, self.diff(args[0], args[1])) if len(args) == 2 else (False, "Invalid args")
        if cmd == "BENCHMARK":
            if not args:
                return False, self.benchmark()
            try:
                sizes = [int(t) for t in args]
            except ValueError:
                return False, "Invalid args"
            if any(s <= 0 for s in sizes):
                return False, "Invalid args"
            return False, self.benchmark(sizes=sizes)
        return False, f"Unknown command: {tokens[0]}"

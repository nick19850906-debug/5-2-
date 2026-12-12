# -*- coding: utf-8 -*-
"""
[파일 역할] Mini Git 저장소 파사드(Facade) 및 CLI 명령어 실행 엔진
======================================================================
[실생활 비유]
- MiniGitRepository는 '은행 창구 매니저'와 같습니다.
- 사용자가 CLI에 "COMMIT ...", "LOG", "PATH ...", "SEARCH ..." 같은
  요청을 입력하면, 매니저가 문법을 검사한 뒤
  ① 그래프 창고(CommitGraph), ② 색인 서랍(InvertedIndex),
  ③ 탐색 전문가(traversal), ④ 정렬 전문가(sorting), ⑤ 문서 비교기(diff)에게
  알맞은 일을 배정하고 결과를 깔끔하게 돌려줍니다.
======================================================================
"""

import os
from typing import Dict, List, Optional, Tuple

from minigit.commit import Commit, generate_unique_hash, now_timestamp
from minigit.diff import diff_files
from minigit.graph import CommitGraph
from minigit.index import InvertedIndex
from minigit.sorting import benchmark_sorting_algorithms, merge_sort
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits


# ======================================================================
# [1구역] Windows 안전 따옴표 인식 명령어 파서
# ======================================================================
def parse_command_line(line: str) -> List[str]:
    """
    한 줄의 CLI 입력을 토큰(명령어 + 인자) 목록으로 분리합니다.

    [특징]
    - 공백이 포함된 인자는 큰따옴표("...") 또는 작은따옴표('...')로 감싸서
      하나의 토큰으로 처리합니다. (예: COMMIT "Add login feature")
    - 옵션 내부 따옴표도 자연스럽게 지원합니다. (예: SEARCH --author="Alice Kim")
    - Windows 파일 경로의 역슬래시(\\)를 깨뜨리지 않고 그대로 보존합니다.
    - 따옴표가 닫히지 않은 잘못된 입력이면 ValueError를 발생시킵니다.
    """
    tokens: List[str] = []
    current: List[str] = []
    in_quote: Optional[str] = None
    token_started = False

    i = 0
    n = len(line)
    while i < n:
        ch = line[i]

        if in_quote is not None:
            # 따옴표 내부에서 이스케이프된 따옴표(\" 또는 \')만 예외적으로 해제
            if ch == "\\" and i + 1 < n and line[i + 1] == in_quote:
                current.append(line[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
                i += 1
                continue
            current.append(ch)
            i += 1
        else:
            if ch in ('"', "'"):
                in_quote = ch
                token_started = True
                i += 1
            elif ch.isspace():
                if token_started:
                    tokens.append("".join(current))
                    current = []
                    token_started = False
                i += 1
            else:
                current.append(ch)
                token_started = True
                i += 1

    if in_quote is not None:
        raise ValueError("Unclosed quote in command line")

    if token_started:
        tokens.append("".join(current))

    return tokens


# ======================================================================
# [2구역] MiniGitRepository 클래스 정의
# ======================================================================
class MiniGitRepository:
    """메모리 상에서 동작하는 Mini Git 저장소 및 명령어 처리기입니다."""

    def __init__(self) -> None:
        self.initialized: bool = False
        self.current_user: Optional[str] = None
        self.current_branch: Optional[str] = None
        # 브랜치 이름 -> 해당 브랜치가 가리키는 최신 커밋 해시 (커밋이 없으면 None)
        self.branches: Dict[str, Optional[str]] = {}
        self.graph: CommitGraph = CommitGraph()
        self.index: InvertedIndex = InvertedIndex()

    # ------------------------------------------------------------------
    # [3구역] 상태 조회 보조 메서드
    # ------------------------------------------------------------------
    def head_commit_hash(self) -> Optional[str]:
        """현재 HEAD가 가리키는 브랜치의 최신 커밋 해시를 반환합니다."""
        if not self.initialized or self.current_branch is None:
            return None
        return self.branches.get(self.current_branch)

    def _branches_at_commit(self, commit_hash: str) -> List[str]:
        """특정 커밋을 현재 가리키고 있는 모든 브랜치 이름 목록을 반환합니다."""
        names = [b for b, h in self.branches.items() if h == commit_hash]
        return merge_sort(names)

    def _format_commit_log_entry(self, commit: Commit, show_branch: bool = True) -> str:
        """LOG 출력에서 커밋 하나를 hash/author/timestamp/message가 식별 가능하게 포맷합니다."""
        header = f"commit {commit.hash} ({commit.author}, {commit.timestamp})"
        if show_branch:
            pointing = self._branches_at_commit(commit.hash)
            if pointing:
                header += f" [{', '.join(pointing)}]"
            else:
                header += f" [{commit.branch}]"
        if commit.is_merge_commit():
            header += f" (merge: {' + '.join(commit.parents)})"
        return f"{header}\n{commit.message}"

    # ------------------------------------------------------------------
    # [4구역] 핵심 저장소 및 브랜치 관리 명령어 (INIT / BRANCH / SWITCH / COMMIT / MERGE)
    # ------------------------------------------------------------------
    def init(self, user_name: str) -> str:
        """저장소를 새로 초기화하고 main 브랜치와 현재 사용자를 설정합니다."""
        clean_user = user_name.strip()
        if not clean_user:
            return "Invalid args"

        self.initialized = True
        self.current_user = clean_user
        self.current_branch = "main"
        self.branches = {"main": None}
        self.graph = CommitGraph()
        self.index = InvertedIndex()

        return (
            "Initialized repository.\n"
            "Current branch: main\n"
            f"Current user: {clean_user}"
        )

    def set_user(self, user_name: str) -> str:
        """현재 커밋 작성자(author)를 변경합니다. (다중 작성자 테스트 편의 기능)"""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        clean_user = user_name.strip()
        if not clean_user:
            return "Invalid args"
        self.current_user = clean_user
        return f"Current user: {clean_user}"

    def branch(self, branch_name: str) -> str:
        """현재 HEAD 커밋을 가리키는 새 브랜치를 생성합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        clean_name = branch_name.strip()
        if not clean_name:
            return "Invalid args"
        if clean_name in self.branches:
            return f"Branch already exists: {clean_name}"

        self.branches[clean_name] = self.head_commit_hash()
        return f"Created branch: {clean_name}"

    def switch(self, branch_name: str) -> str:
        """HEAD를 지정한 브랜치로 이동합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        clean_name = branch_name.strip()
        if not clean_name:
            return "Invalid args"
        if clean_name not in self.branches:
            return f"Unknown branch: {clean_name}"

        self.current_branch = clean_name
        return f"Switched to branch: {clean_name}"

    def commit(self, message: str, timestamp: Optional[str] = None) -> Tuple[Optional[Commit], str]:
        """현재 HEAD를 부모로 하는 새 커밋을 만들고 역색인을 즉시 갱신합니다."""
        if not self.initialized or self.current_branch is None or self.current_user is None:
            return None, "Repository not initialized. Run: INIT <user_name>"

        clean_msg = message.strip()
        if not clean_msg:
            return None, "Invalid args"

        head_hash = self.head_commit_hash()
        parents = [head_hash] if head_hash is not None else []
        ts = timestamp if timestamp is not None else now_timestamp()
        seq = self.graph.next_seq()

        commit_hash = generate_unique_hash(
            message=clean_msg,
            author=self.current_user,
            timestamp=ts,
            parents=parents,
            seq=seq,
            existing_hashes=self.graph.existing_hashes(),
        )

        new_commit = Commit(
            hash=commit_hash,
            message=clean_msg,
            author=self.current_user,
            timestamp=ts,
            parents=parents,
            seq=seq,
            branch=self.current_branch,
        )

        # 1) DAG 그래프에 커밋 추가
        self.graph.add_commit(new_commit)
        # 2) 현재 브랜치 HEAD 포인터를 새 커밋으로 이동
        self.branches[self.current_branch] = commit_hash
        # 3) 역색인(keyword, author) 즉시 갱신
        self.index.index_commit(new_commit)

        return new_commit, f"[{self.current_branch} {commit_hash}] {clean_msg}"

    def merge(self, target_branch: str, timestamp: Optional[str] = None) -> Tuple[Optional[Commit], str]:
        """
        [보너스 과제 2] 지정한 브랜치를 현재 브랜치로 병합하여
        부모가 2개인 merge commit(parents=[current_head, target_head])을 생성합니다.
        """
        if not self.initialized or self.current_branch is None or self.current_user is None:
            return None, "Repository not initialized. Run: INIT <user_name>"

        clean_target = target_branch.strip()
        if not clean_target:
            return None, "Invalid args"
        if clean_target not in self.branches:
            return None, f"Unknown branch: {clean_target}"
        if clean_target == self.current_branch:
            return None, f"Cannot merge branch into itself: {clean_target}"

        current_head = self.head_commit_hash()
        target_head = self.branches[clean_target]

        if current_head is None or target_head is None:
            return None, "Cannot merge: one of the branches has no commits."
        if current_head == target_head:
            return None, "Already up to date."

        parents = [current_head, target_head]
        merge_msg = f"Merge branch '{clean_target}' into {self.current_branch}"
        ts = timestamp if timestamp is not None else now_timestamp()
        seq = self.graph.next_seq()

        commit_hash = generate_unique_hash(
            message=merge_msg,
            author=self.current_user,
            timestamp=ts,
            parents=parents,
            seq=seq,
            existing_hashes=self.graph.existing_hashes(),
        )

        merge_commit = Commit(
            hash=commit_hash,
            message=merge_msg,
            author=self.current_user,
            timestamp=ts,
            parents=parents,
            seq=seq,
            branch=self.current_branch,
        )

        self.graph.add_commit(merge_commit)
        self.branches[self.current_branch] = commit_hash
        self.index.index_commit(merge_commit)

        return (
            merge_commit,
            f"[{self.current_branch} {commit_hash}] {merge_msg} "
            f"(parents: {current_head}, {target_head})",
        )

    # ------------------------------------------------------------------
    # [5구역] 로그 / 탐색 / 검색 명령어 (LOG / PATH / ANCESTORS / SEARCH)
    # ------------------------------------------------------------------
    def log(self, sort_by: Optional[str] = None) -> str:
        """
        커밋 로그를 출력합니다.
        - 옵션 없음: 위상 정렬 (부모 커밋이 항상 자식 커밋보다 먼저 출력)
        - sort_by="date": 직접 구현한 merge_sort로 timestamp 기준 정렬
        - sort_by="author": 직접 구현한 merge_sort로 author 이름 기준 정렬
        """
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"

        all_commits = self.graph.all_commits()
        if not all_commits:
            return "No commits yet."

        if sort_by is None:
            ordered = topological_sort_commits(self.graph)
            return "\n".join(self._format_commit_log_entry(c, show_branch=True) for c in ordered)

        mode = sort_by.lower()
        if mode == "date":
            # 동률(같은 초) 발생 시 생성 순번(seq)과 해시로 안정적이고 일관된 순서 유지
            ordered = merge_sort(all_commits, key=lambda c: (c.timestamp, c.seq, c.hash))
            return "\n".join(self._format_commit_log_entry(c, show_branch=False) for c in ordered)

        if mode == "author":
            # 작성자 이름 알파벳순 정렬 (대소문자 일관성 + 원문 + 생성순번으로 안정 정렬)
            ordered = merge_sort(
                all_commits,
                key=lambda c: (c.author.lower(), c.author, c.timestamp, c.seq, c.hash),
            )
            return "\n".join(self._format_commit_log_entry(c, show_branch=False) for c in ordered)

        return "Invalid args"

    def path(self, commit1: str, commit2: str) -> str:
        """두 커밋 사이의 무방향 최단 경로를 찾아 출력합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        if not self.graph.has_commit(commit1):
            return f"Unknown commit: {commit1}"
        if not self.graph.has_commit(commit2):
            return f"Unknown commit: {commit2}"

        result = shortest_path(self.graph, commit1, commit2)
        if result is None:
            return "No path"
        return f"Path: {' -> '.join(result)}"

    def ancestors(self, commit_hash: str) -> str:
        """특정 커밋의 모든 조상 커밋을 빠짐없이 출력합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        if not self.graph.has_commit(commit_hash):
            return f"Unknown commit: {commit_hash}"

        ancestor_list = get_ancestors(self.graph, commit_hash)
        if not ancestor_list:
            return "No ancestors."

        lines = [f"Ancestors of {commit_hash} ({len(ancestor_list)}):"]
        for c in ancestor_list:
            lines.append(f"- {c.hash} ({c.author}, {c.timestamp}): {c.message}")
        return "\n".join(lines)

    def search(self, keyword: Optional[str] = None, author: Optional[str] = None) -> str:
        """역색인을 사용하여 키워드 또는 작성자 기준으로 커밋을 고속 검색합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"

        if author is not None:
            if not author.strip():
                return "Invalid args"
            matched_hashes = self.index.search_by_author(author)
        elif keyword is not None:
            if not keyword.strip():
                return "Invalid args"
            matched_hashes = self.index.search_by_keyword(keyword)
        else:
            return "Invalid args"

        if not matched_hashes:
            return "Found 0 commits."

        noun = "commit" if len(matched_hashes) == 1 else "commits"
        lines = [f"Found {len(matched_hashes)} {noun}:"]
        for h in matched_hashes:
            c = self.graph.get_commit(h)
            if c is not None:
                lines.append(f"- {c.hash}: {c.message} ({c.author}, {c.timestamp})")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # [6구역] 보너스 명령어 (DIFF / BENCHMARK) 및 상태/도움말
    # ------------------------------------------------------------------
    def diff(self, file1: str, file2: str) -> str:
        """[보너스 과제 1] 두 텍스트 파일을 LCS DP 알고리즘으로 줄 단위 비교합니다."""
        if not os.path.isfile(file1):
            return f"File not found: {file1}"
        if not os.path.isfile(file2):
            return f"File not found: {file2}"
        _, formatted = diff_files(file1, file2)
        return formatted

    def benchmark(self, sizes: Optional[List[int]] = None) -> str:
        """[보너스 과제 3] 직접 구현한 정렬 알고리즘 3종의 입력 크기별 실행 시간을 비교합니다."""
        rows = benchmark_sorting_algorithms(sizes=sizes)
        lines = [
            "Sorting Algorithm Benchmark (custom implementations, no sorted()/list.sort()):",
            f"{'Input N':>10} | {'Merge Sort (ms)':>16} | {'Quick Sort (ms)':>16} | {'Insertion Sort (ms)':>20}",
            "-" * 72,
        ]
        for r in rows:
            ins_text = f"{r['insertion_ms']:20.3f}" if r["insertion_ms"] is not None else f"{'skipped (>3000)':>20}"
            lines.append(
                f"{r['size']:>10} | {r['merge_ms']:>16.3f} | {r['quick_ms']:>16.3f} | {ins_text}"
            )
        return "\n".join(lines)

    def status(self) -> str:
        """현재 저장소의 브랜치, HEAD, 사용자, 커밋 수를 요약 출력합니다."""
        if not self.initialized:
            return "Repository not initialized. Run: INIT <user_name>"
        branch_names = merge_sort(list(self.branches.keys()))
        lines = [
            f"Current user: {self.current_user}",
            f"Current branch: {self.current_branch}",
            f"HEAD commit: {self.head_commit_hash() or '(none)'}",
            f"Total commits: {len(self.graph.commits)}",
            "Branches:",
        ]
        for b in branch_names:
            marker = "*" if b == self.current_branch else " "
            lines.append(f"  {marker} {b} -> {self.branches[b] or '(no commits)'}")
        return "\n".join(lines)

    def help_text(self) -> str:
        """사용 가능한 모든 명령어 안내 문구를 반환합니다."""
        return "\n".join(
            [
                "Mini Git Commands (case-insensitive):",
                '  INIT <user_name>              Initialize repository with main branch and author',
                '  BRANCH <branch_name>          Create a new branch at current HEAD',
                '  SWITCH <branch_name>          Switch HEAD to another branch',
                '  COMMIT <message>              Create a new commit on current branch',
                '  LOG                           Show commits in topological order (parent before child)',
                '  LOG --sort-by=date|author     Show commits sorted by date or author (custom Merge Sort)',
                '  PATH <commit1> <commit2>      Find shortest undirected path between two commits',
                '  ANCESTORS <commit_hash>       List all reachable ancestor commits',
                '  SEARCH <keyword>              Search commits by keyword (Inverted Index)',
                '  SEARCH --author=<name>        Search commits by author (Inverted Index)',
                '  MERGE <branch_name>           [Bonus] Create a 2-parent merge commit',
                '  DIFF <file1> <file2>          [Bonus] Line-by-line LCS diff of two text files',
                '  BENCHMARK [n1 n2 ...]         [Bonus] Compare Merge/Quick/Insertion Sort runtimes',
                '  USER <user_name>              Change current commit author',
                '  STATUS                        Show current branch, HEAD, and branches',
                '  HELP                          Show this help message',
                '  EXIT / QUIT                   Exit Mini Git',
            ]
        )

    # ------------------------------------------------------------------
    # [7구역] CLI 한 줄 명령어 디스패처 (파싱 -> 검증 -> 실행)
    # ------------------------------------------------------------------
    def execute_command(self, line: str) -> Tuple[bool, str]:
        """
        CLI 한 줄 입력을 파싱하고 실행합니다.

        반환값: (should_exit: bool, output_text: str)
        - should_exit가 True이면 REPL 루프를 종료합니다.
        """
        stripped = line.strip()
        if not stripped:
            return False, ""

        try:
            tokens = parse_command_line(stripped)
        except ValueError:
            return False, "Invalid args"

        if not tokens:
            return False, ""

        cmd = tokens[0].upper()
        args = tokens[1:]

        if cmd in ("EXIT", "QUIT"):
            if args:
                return False, "Invalid args"
            return True, "Bye!"

        if cmd == "HELP":
            return False, self.help_text()

        if cmd == "STATUS":
            if args:
                return False, "Invalid args"
            return False, self.status()

        if cmd == "INIT":
            if len(args) != 1:
                return False, "Invalid args"
            return False, self.init(args[0])

        if cmd == "USER":
            if len(args) != 1:
                return False, "Invalid args"
            return False, self.set_user(args[0])

        if cmd == "BRANCH":
            if len(args) != 1:
                return False, "Invalid args"
            return False, self.branch(args[0])

        if cmd == "SWITCH":
            if len(args) != 1:
                return False, "Invalid args"
            return False, self.switch(args[0])

        if cmd == "COMMIT":
            if len(args) != 1:
                return False, "Invalid args"
            _, msg = self.commit(args[0])
            return False, msg

        if cmd == "MERGE":
            if len(args) != 1:
                return False, "Invalid args"
            _, msg = self.merge(args[0])
            return False, msg

        if cmd == "LOG":
            if len(args) == 0:
                return False, self.log(sort_by=None)
            if len(args) == 1 and args[0].lower().startswith("--sort-by="):
                sort_value = args[0].split("=", 1)[1].strip()
                if sort_value.lower() not in ("date", "author"):
                    return False, "Invalid args"
                return False, self.log(sort_by=sort_value)
            return False, "Invalid args"

        if cmd == "PATH":
            if len(args) != 2:
                return False, "Invalid args"
            return False, self.path(args[0], args[1])

        if cmd == "ANCESTORS":
            if len(args) != 1:
                return False, "Invalid args"
            return False, self.ancestors(args[0])

        if cmd == "SEARCH":
            if len(args) != 1:
                return False, "Invalid args"
            raw_arg = args[0]
            if raw_arg.lower().startswith("--author="):
                author_val = raw_arg.split("=", 1)[1]
                return False, self.search(author=author_val)
            if raw_arg.startswith("--"):
                return False, "Invalid args"
            return False, self.search(keyword=raw_arg)

        if cmd == "DIFF":
            if len(args) != 2:
                return False, "Invalid args"
            return False, self.diff(args[0], args[1])

        if cmd == "BENCHMARK":
            if not args:
                return False, self.benchmark()
            sizes: List[int] = []
            for token in args:
                try:
                    val = int(token)
                except ValueError:
                    return False, "Invalid args"
                if val <= 0:
                    return False, "Invalid args"
                sizes.append(val)
            return False, self.benchmark(sizes=sizes)

        return False, f"Unknown command: {tokens[0]}"

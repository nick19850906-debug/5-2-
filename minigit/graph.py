# -*- coding: utf-8 -*-
"""
[파일 역할] DAG(방향성 비순환 그래프) 기반 커밋 저장소
======================================================================
[실생활 비유]
- CommitGraph는 '가계도(족보) 보관함'입니다.
- 각 커밋은 사람(노드)이고, 부모 커밋과의 연결은 '부모 -> 자식' 화살표(간선)입니다.
- 자식이 자기 할아버지의 부모가 될 수 없듯, 화살표를 따라가다 자기 자신으로
  되돌아오는 순환(Cycle)은 절대 발생할 수 없습니다. 이를 DAG라고 합니다.
- 해시맵(dict)에 커밋 해시를 열쇠(Key)로 저장해 두므로, 커밋이 10만 개가 되어도
  원하는 커밋을 O(1) 시간에 단번에 찾아낼 수 있습니다.
======================================================================
"""

from typing import Dict, List, Optional, Set

from minigit.commit import Commit


# ======================================================================
# [1구역] CommitGraph 클래스 정의
# ======================================================================
class CommitGraph:
    """커밋 노드들을 해시맵으로 관리하고 DAG 불변식을 보장하는 그래프 클래스입니다."""

    def __init__(self) -> None:
        # 해시맵 저장소: commit_hash -> Commit 객체 (평균 O(1) 조회)
        self.commits: Dict[str, Commit] = {}
        # 정방향 인접 리스트: parent_hash -> [child_hash1, child_hash2, ...]
        # 위상 정렬(LOG)에서 부모가 먼저 출력된 뒤 자식들을 빠르게 찾기 위해 유지합니다.
        self.children: Dict[str, List[str]] = {}
        # 세션 내 커밋 생성 순서 기록용 카운터
        self._seq_counter: int = 0

    # ------------------------------------------------------------------
    # [2구역] 조회 헬퍼 메서드
    # ------------------------------------------------------------------
    def next_seq(self) -> int:
        """다음 커밋에 부여할 단조 증가 순번을 반환합니다."""
        self._seq_counter += 1
        return self._seq_counter

    def has_commit(self, commit_hash: str) -> bool:
        """해당 해시의 커밋이 저장소에 존재하는지 O(1)로 확인합니다."""
        return commit_hash in self.commits

    def get_commit(self, commit_hash: str) -> Optional[Commit]:
        """해시로 Commit 객체를 O(1)로 조회합니다. 없으면 None을 반환합니다."""
        return self.commits.get(commit_hash)

    def all_commits(self) -> List[Commit]:
        """저장된 모든 Commit 객체 목록을 반환합니다."""
        return list(self.commits.values())

    def existing_hashes(self) -> Set[str]:
        """현재 저장된 모든 커밋 해시 집합을 반환합니다."""
        return set(self.commits.keys())

    # ------------------------------------------------------------------
    # [3구역] DAG 불변식 검증 및 커밋 추가
    # ------------------------------------------------------------------
    def _is_reachable_downward(self, start_hash: str, target_hash: str) -> bool:
        """
        start_hash에서 자식 방향(parent -> child) 간선을 따라 target_hash에
        도달할 수 있는지 BFS로 확인합니다. (사이클 방지 검사용)
        """
        if start_hash == target_hash:
            return True
        visited: Set[str] = {start_hash}
        queue: List[str] = [start_hash]
        head = 0  # 리스트 pop(0)의 O(N) 비용을 피하기 위한 읽기 포인터

        while head < len(queue):
            curr = queue[head]
            head += 1
            for child in self.children.get(curr, []):
                if child == target_hash:
                    return True
                if child not in visited:
                    visited.add(child)
                    queue.append(child)
        return False

    def add_commit(self, commit: Commit) -> None:
        """
        새 커밋 노드를 DAG 그래프에 안전하게 추가합니다.

        [검증 규칙]
        1) 해시 중복 금지: 이미 같은 해시가 있으면 ValueError
        2) 부모 존재 확인: 부모 목록에 없는 해시가 섞여 있으면 KeyError
        3) 비순환(DAG) 보장: 자기 자신을 부모로 삼거나 순환이 생기는 경우 ValueError
        """
        if commit.hash in self.commits:
            raise ValueError(f"Duplicate commit hash: {commit.hash}")

        for parent_hash in commit.parents:
            if parent_hash == commit.hash:
                raise ValueError(f"Cycle detected: commit {commit.hash} cannot be its own parent")
            if parent_hash not in self.commits:
                raise KeyError(f"Unknown commit: {parent_hash}")
            # 만약 새 커밋에서 출발해 parent_hash로 갈 수 있다면 사이클이 형성됩니다.
            if self._is_reachable_downward(commit.hash, parent_hash):
                raise ValueError(f"Cycle detected involving {commit.hash} and {parent_hash}")

        # 1) 해시맵에 커밋 저장
        self.commits[commit.hash] = commit
        # 2) 새 커밋의 자식 목록 초기화
        self.children[commit.hash] = []
        # 3) 각 부모의 자식 목록에 현재 커밋을 연결 (parent -> child 방향 간선 등록)
        for parent_hash in commit.parents:
            self.children[parent_hash].append(commit.hash)

    # ------------------------------------------------------------------
    # [4구역] 무방향 인접 리스트 생성 (최단 경로 PATH 탐색용)
    # ------------------------------------------------------------------
    def build_undirected_adjacency(self) -> Dict[str, List[str]]:
        """
        커밋-부모 연결을 무방향 간선(양방향 통행 가능)으로 간주한 인접 리스트를 만듭니다.

        [실생활 비유]
        - 원래 족보는 '부모 -> 자식' 일방통행이지만,
          '나와 사촌이 몇 촌(몇 다리) 떨어져 있는지' 계산할 때는
          부모로 올라갔다가 다시 자식으로 내려올 수 있도록 양방향 도로를 여는 것과 같습니다.
        """
        adj: Dict[str, List[str]] = {h: [] for h in self.commits}
        for commit_hash, commit in self.commits.items():
            for parent_hash in commit.parents:
                if parent_hash in adj:
                    adj[commit_hash].append(parent_hash)
                    adj[parent_hash].append(commit_hash)
        return adj

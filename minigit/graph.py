# -*- coding: utf-8 -*-
"""DAG(방향성 비순환 그래프) 기반 커밋 저장소."""

from typing import Dict, List, Optional, Set

from minigit.commit import Commit


class CommitGraph:
    """해시맵(dict)으로 커밋을 O(1) 조회하고 DAG 비순환 규칙을 보장하는 그래프."""

    def __init__(self) -> None:
        self.commits: Dict[str, Commit] = {}
        self.children: Dict[str, List[str]] = {}
        self._seq_counter: int = 0

    def next_seq(self) -> int:
        """단조 증가하는 커밋 생성 순번을 반환한다."""
        self._seq_counter += 1
        return self._seq_counter

    def has_commit(self, commit_hash: str) -> bool:
        """해시 존재 여부를 O(1)로 확인한다."""
        return commit_hash in self.commits

    def get_commit(self, commit_hash: str) -> Optional[Commit]:
        """해시로 Commit 객체를 O(1) 조회한다."""
        return self.commits.get(commit_hash)

    def all_commits(self) -> List[Commit]:
        """저장된 전체 커밋 목록을 반환한다."""
        return list(self.commits.values())

    def existing_hashes(self) -> Set[str]:
        """저장된 전체 커밋 해시 집합을 반환한다."""
        return set(self.commits.keys())

    def _is_reachable_downward(self, start_hash: str, target_hash: str) -> bool:
        """부모->자식 방향으로 start_hash에서 target_hash에 도달 가능한지 BFS로 검사한다."""
        if start_hash == target_hash:
            return True
        visited: Set[str] = {start_hash}
        queue: List[str] = [start_hash]
        head = 0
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
        """해시 중복·부모 존재·사이클 여부를 검증한 뒤 커밋을 DAG에 추가한다."""
        if commit.hash in self.commits:
            raise ValueError(f"Duplicate commit hash: {commit.hash}")

        for parent_hash in commit.parents:
            if parent_hash == commit.hash:
                raise ValueError(f"Cycle detected: {commit.hash}")
            if parent_hash not in self.commits:
                raise KeyError(f"Unknown commit: {parent_hash}")
            if self._is_reachable_downward(commit.hash, parent_hash):
                raise ValueError(f"Cycle detected: {commit.hash} -> {parent_hash}")

        self.commits[commit.hash] = commit
        self.children[commit.hash] = []
        for parent_hash in commit.parents:
            self.children[parent_hash].append(commit.hash)

    def build_undirected_adjacency(self) -> Dict[str, List[str]]:
        """커밋-부모 연결을 무방향(양방향) 간선으로 간주한 인접 리스트를 생성한다."""
        adj: Dict[str, List[str]] = {h: [] for h in self.commits}
        for commit_hash, commit in self.commits.items():
            for parent_hash in commit.parents:
                if parent_hash in adj:
                    adj[commit_hash].append(parent_hash)
                    adj[parent_hash].append(commit_hash)
        return adj

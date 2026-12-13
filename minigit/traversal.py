# -*- coding: utf-8 -*-
"""그래프 탐색 알고리즘: 위상 정렬(LOG), 최단 경로(PATH), 조상 탐색(ANCESTORS)."""

from typing import Dict, List, Optional, Set

from minigit.commit import Commit
from minigit.graph import CommitGraph
from minigit.sorting import merge_sort


def topological_sort_commits(graph: CommitGraph) -> List[Commit]:
    """Kahn's Algorithm 위상 정렬: 부모 커밋이 항상 자식 커밋보다 먼저 출력된다."""
    commits = graph.commits
    if not commits:
        return []

    in_degree: Dict[str, int] = {
        h: len([p for p in c.parents if p in commits]) for h, c in commits.items()
    }
    ready = merge_sort(
        [h for h, deg in in_degree.items() if deg == 0],
        key=lambda h: (commits[h].seq, h),
    )

    ordered: List[Commit] = []
    while ready:
        curr_hash = ready.pop(0)
        ordered.append(commits[curr_hash])

        newly_ready: List[str] = []
        for child_hash in graph.children.get(curr_hash, []):
            in_degree[child_hash] -= 1
            if in_degree[child_hash] == 0:
                newly_ready.append(child_hash)

        if newly_ready:
            ready.extend(newly_ready)
            ready = merge_sort(ready, key=lambda h: (commits[h].seq, h))

    if len(ordered) != len(commits):
        raise ValueError("Cycle detected: commit graph is not a valid DAG")
    return ordered


def shortest_path(
    graph: CommitGraph,
    start_hash: str,
    end_hash: str,
) -> Optional[List[str]]:
    """무방향 BFS + 레벨별 DP로 최단 경로를 찾는다.

    - 도달 불가 시 None 반환 (CLI에서 'No path' 출력)
    - 최단 경로 동률 시 'hash1->hash2->...' 문자열 사전순 최소 경로를 선택한다.
    """
    if not graph.has_commit(start_hash):
        raise KeyError(f"Unknown commit: {start_hash}")
    if not graph.has_commit(end_hash):
        raise KeyError(f"Unknown commit: {end_hash}")
    if start_hash == end_hash:
        return [start_hash]

    adj = graph.build_undirected_adjacency()
    dist: Dict[str, int] = {start_hash: 0}
    levels: List[List[str]] = [[start_hash]]
    queue: List[str] = [start_hash]
    head = 0

    while head < len(queue):
        curr = queue[head]
        head += 1
        curr_d = dist[curr]
        if end_hash in dist and curr_d >= dist[end_hash]:
            continue
        for nb in adj.get(curr, []):
            if nb not in dist:
                next_d = curr_d + 1
                dist[nb] = next_d
                if len(levels) <= next_d:
                    levels.append([])
                levels[next_d].append(nb)
                queue.append(nb)

    if end_hash not in dist:
        return None

    best_str: Dict[str, str] = {start_hash: start_hash}
    best_nodes: Dict[str, List[str]] = {start_hash: [start_hash]}
    for d in range(dist[end_hash]):
        for u in levels[d]:
            for v in adj.get(u, []):
                if dist.get(v) == d + 1:
                    cand = f"{best_str[u]}->{v}"
                    if v not in best_str or cand < best_str[v]:
                        best_str[v] = cand
                        best_nodes[v] = best_nodes[u] + [v]
    return best_nodes[end_hash]


def get_ancestors(graph: CommitGraph, commit_hash: str) -> List[Commit]:
    """부모 방향 BFS로 도달 가능한 모든 조상 커밋을 중복 없이 수집한다."""
    start = graph.get_commit(commit_hash)
    if start is None:
        raise KeyError(f"Unknown commit: {commit_hash}")

    visited: Set[str] = set()
    queue: List[str] = []
    for p in start.parents:
        if p not in visited and graph.has_commit(p):
            visited.add(p)
            queue.append(p)

    ancestors: List[Commit] = []
    head = 0
    while head < len(queue):
        curr_hash = queue[head]
        head += 1
        curr = graph.get_commit(curr_hash)
        if curr is None:
            continue
        ancestors.append(curr)
        for p in curr.parents:
            if p not in visited and graph.has_commit(p):
                visited.add(p)
                queue.append(p)
    return ancestors

# -*- coding: utf-8 -*-
"""
[파일 역할] 커밋 그래프 탐색 알고리즘 (위상 정렬 / 최단 경로 / 조상 탐색)
======================================================================
[실생활 비유]
1. 위상 정렬 (topological_sort_commits — LOG 명령어):
   - 요리 레시피에서 '재료 손질 -> 볶기 -> 접시에 담기'처럼,
     선행 작업(부모 커밋)이 반드시 후행 작업(자식 커밋)보다 먼저 나오도록
     순서를 줄 세우는 알고리즘(Kahn's Algorithm)입니다.

2. 최단 경로 (shortest_path — PATH 명령어):
   - 지하철 노선도에서 두 역 사이의 '최소 환승/최소 정거장 경로'를 찾는
     너비 우선 탐색(BFS)입니다.
   - 만약 거리가 똑같은 최단 경로가 여러 개라면,
     "hash1->hash2->..." 문자열이 사전순으로 가장 앞서는 경로를 정확히 선택합니다.

3. 조상 탐색 (get_ancestors — ANCESTORS 명령어):
   - 족보에서 '나'로부터 엄마/아빠, 할머니/할아버지... 시조까지
     모든 조상을 한 명도 빠뜨리지 않고 찾아 올라가는 그래프 탐색(BFS)입니다.
======================================================================
"""

from typing import Dict, List, Optional, Set

from minigit.commit import Commit
from minigit.graph import CommitGraph
from minigit.sorting import merge_sort


# ======================================================================
# [1구역] 위상 정렬 (Kahn's Algorithm) — 부모가 항상 자식보다 먼저 출력
# - 시간복잡도: O(V log V + E) (준비 목록의 결정적 순서 유지를 위한 merge_sort 포함)
# ======================================================================
def topological_sort_commits(graph: CommitGraph) -> List[Commit]:
    """
    커밋 그래프(DAG)를 '부모 커밋 -> 자식 커밋' 순서가 항상 지켜지도록 위상 정렬합니다.

    [동작 단계]
    1) 각 커밋의 진입차수(in_degree) = 부모 커밋 개수로 초기화합니다.
    2) 진입차수가 0인 커밋(부모가 없는 최초 커밋)들을 준비 목록(ready)에 넣습니다.
    3) 준비 목록에서 (생성순번 seq, 해시)가 가장 앞서는 커밋을 꺼내 결과에 담습니다.
    4) 방금 꺼낸 커밋의 모든 자식 커밋의 진입차수를 1씩 줄이고,
       진입차수가 0이 된 자식(= 모든 부모가 이미 출력 완료된 자식)을 준비 목록에 넣습니다.
    5) 모든 커밋을 다 꺼내지 못했다면 DAG에 순환(Cycle)이 있다는 뜻이므로 예외를 발생시킵니다.
    """
    commits = graph.commits
    if not commits:
        return []

    # 1) 모든 커밋의 진입차수(부모 수) 계산
    in_degree: Dict[str, int] = {}
    for commit_hash, commit in commits.items():
        # 그래프 내에 존재하는 부모만 진입차수로 집계합니다.
        valid_parents = [p for p in commit.parents if p in commits]
        in_degree[commit_hash] = len(valid_parents)

    # 2) 진입차수가 0인 루트 커밋 수집 (직접 구현한 merge_sort로 결정적 순서 보장)
    ready: List[str] = [h for h, deg in in_degree.items() if deg == 0]
    ready = merge_sort(ready, key=lambda h: (commits[h].seq, h))

    ordered_commits: List[Commit] = []

    # 3) 준비된 커밋이 빌 때까지 반복
    while ready:
        # 가장 앞선 커밋(부모가 모두 처리된 커밋 중 가장 오래된 것)을 선택
        curr_hash = ready.pop(0)
        ordered_commits.append(commits[curr_hash])

        # 4) 현재 커밋의 자식 커밋들의 진입차수를 1 감소
        newly_ready: List[str] = []
        for child_hash in graph.children.get(curr_hash, []):
            in_degree[child_hash] -= 1
            if in_degree[child_hash] == 0:
                newly_ready.append(child_hash)

        if newly_ready:
            ready.extend(newly_ready)
            # Python 내장 sorted() 대신 직접 구현한 merge_sort로 정렬 유지
            ready = merge_sort(ready, key=lambda h: (commits[h].seq, h))

    # 5) 사이클 안전성 검증
    if len(ordered_commits) != len(commits):
        raise ValueError("Cycle detected: commit graph is not a valid DAG")

    return ordered_commits


# ======================================================================
# [2구역] 무방향 최단 경로 탐색 (BFS + 레벨별 사전순 최적 DP)
# - 시간복잡도: O(V + E) 그래프 탐색 + 최단 경로 문자열 비교
# ======================================================================
def shortest_path(
    graph: CommitGraph,
    start_hash: str,
    end_hash: str,
) -> Optional[List[str]]:
    """
    두 커밋(start_hash, end_hash) 사이의 무방향 최단 경로(간선 수 최소)를 찾습니다.

    [규칙]
    - 커밋-부모 연결을 무방향 간선으로 간주합니다.
    - 도달 불가능하면 None을 반환합니다. (CLI에서 'No path' 출력)
    - 최단 경로가 여러 개면, "hash1->hash2->..." 문자열로 만들었을 때
      사전순(lexicographical order)이 가장 작은 경로를 정확히 선택합니다.

    [왜 이 알고리즘이 100% 정확한가?]
    1) 1단계 BFS로 각 노드의 최단 거리 dist[v]를 정확히 계산합니다.
    2) 2단계에서 거리 d = 0, 1, ..., dist[end_hash] 순서로 레벨을 진행하며,
       dist[u] + 1 == dist[v]인 최단 간선만 사용해 각 노드 v까지의
       사전순 최소 경로 문자열 best_str[v]를 갱신합니다.
    3) 같은 거리 d의 경로는 끝 노드 u가 동일하므로 한 경로가 다른 경로의 진접두사가
       될 수 없어, 최적 부분 구조(Optimal Substructure)가 수학적으로 성립합니다.
    """
    if not graph.has_commit(start_hash):
        raise KeyError(f"Unknown commit: {start_hash}")
    if not graph.has_commit(end_hash):
        raise KeyError(f"Unknown commit: {end_hash}")

    if start_hash == end_hash:
        return [start_hash]

    adj = graph.build_undirected_adjacency()

    # 1단계: BFS로 start_hash에서 각 노드까지의 최단 거리(간선 수)와 레벨별 노드 목록 계산
    dist: Dict[str, int] = {start_hash: 0}
    levels: List[List[str]] = [[start_hash]]
    queue: List[str] = [start_hash]
    head = 0

    while head < len(queue):
        curr = queue[head]
        head += 1
        curr_d = dist[curr]

        # 이미 목표 지점의 최단 거리보다 깊은 레벨은 더 탐색할 필요가 없습니다.
        if end_hash in dist and curr_d >= dist[end_hash]:
            continue

        for neighbor in adj.get(curr, []):
            if neighbor not in dist:
                next_d = curr_d + 1
                dist[neighbor] = next_d
                if len(levels) <= next_d:
                    levels.append([])
                levels[next_d].append(neighbor)
                queue.append(neighbor)

    # 목표 커밋에 도달하지 못했으면 경로 없음(None) 반환
    if end_hash not in dist:
        return None

    # 2단계: 최단 거리 레이어(0 -> dist[end_hash])를 따라 사전순 최소 경로 문자열 DP 갱신
    target_dist = dist[end_hash]
    best_path_str: Dict[str, str] = {start_hash: start_hash}
    best_path_nodes: Dict[str, List[str]] = {start_hash: [start_hash]}

    for d in range(target_dist):
        for u in levels[d]:
            u_str = best_path_str[u]
            u_nodes = best_path_nodes[u]
            for v in adj.get(u, []):
                # 최단 경로를 구성하는 간선(거리가 정확히 1 증가하는 간선)만 고려
                if dist.get(v) == d + 1:
                    candidate_str = f"{u_str}->{v}"
                    if v not in best_path_str or candidate_str < best_path_str[v]:
                        best_path_str[v] = candidate_str
                        best_path_nodes[v] = u_nodes + [v]

    return best_path_nodes[end_hash]


# ======================================================================
# [3구역] 모든 조상 커밋 탐색 (BFS)
# - 시간복잡도: O(V + E)
# ======================================================================
def get_ancestors(graph: CommitGraph, commit_hash: str) -> List[Commit]:
    """
    특정 커밋(commit_hash)에서 부모 방향 간선을 따라 도달 가능한
    모든 조상 커밋을 중복 없이 찾아 반환합니다.

    - 자기 자신(commit_hash)은 조상에 포함하지 않습니다.
    - 병합 커밋(부모 2개)으로 인해 다이아몬드 구조가 생겨도
      visited 집합으로 각 조상을 정확히 한 번씩만 수집합니다.
    """
    start_commit = graph.get_commit(commit_hash)
    if start_commit is None:
        raise KeyError(f"Unknown commit: {commit_hash}")

    visited: Set[str] = set()
    queue: List[str] = []
    head = 0

    # 1) 시작 커밋의 직계 부모들을 큐에 먼저 넣습니다.
    for parent_hash in start_commit.parents:
        if parent_hash not in visited and graph.has_commit(parent_hash):
            visited.add(parent_hash)
            queue.append(parent_hash)

    ancestors: List[Commit] = []

    # 2) BFS로 조상의 조상까지 빠짐없이 탐색
    while head < len(queue):
        curr_hash = queue[head]
        head += 1
        curr_commit = graph.get_commit(curr_hash)
        if curr_commit is None:
            continue

        ancestors.append(curr_commit)

        for parent_hash in curr_commit.parents:
            if parent_hash not in visited and graph.has_commit(parent_hash):
                visited.add(parent_hash)
                queue.append(parent_hash)

    return ancestors

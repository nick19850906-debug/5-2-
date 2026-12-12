# -*- coding: utf-8 -*-
"""
[패키지 역할] Mini Git 핵심 자료구조 및 알고리즘 패키지
======================================================================
- commit.py     : Commit 노드 모델 & 세션 내 유일 해시 생성
- graph.py      : DAG 기반 커밋 저장소 (해시맵 + 사이클 방지)
- traversal.py  : 위상 정렬(Kahn), 최단 경로(BFS+DP), 조상 탐색(BFS)
- index.py      : 역색인 (keyword -> hashes, author -> hashes)
- sorting.py    : 직접 구현 정렬 3종 (Merge / Quick / Insertion) & 벤치마크
- diff.py       : 보너스 1 — LCS DP 기반 줄 단위 텍스트 Diff
- repository.py : MiniGit 저장소 파사드 및 명령어 실행 엔진
======================================================================
"""

from minigit.commit import Commit
from minigit.diff import DiffEntry, diff_files, diff_lines
from minigit.graph import CommitGraph
from minigit.index import InvertedIndex, tokenize_message
from minigit.repository import MiniGitRepository, parse_command_line
from minigit.sorting import (
    benchmark_sorting_algorithms,
    insertion_sort,
    merge_sort,
    quick_sort,
)
from minigit.traversal import get_ancestors, shortest_path, topological_sort_commits

__all__ = [
    "Commit",
    "CommitGraph",
    "DiffEntry",
    "InvertedIndex",
    "MiniGitRepository",
    "benchmark_sorting_algorithms",
    "diff_files",
    "diff_lines",
    "get_ancestors",
    "insertion_sort",
    "merge_sort",
    "parse_command_line",
    "quick_sort",
    "shortest_path",
    "tokenize_message",
    "topological_sort_commits",
]

# -*- coding: utf-8 -*-
"""보너스 과제 1: LCS(최장 공통 부분 수열) DP 기반 줄 단위 텍스트 Diff."""

from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class DiffEntry:
    """줄 단위 비교 항목: ' '(공통), '-'(삭제), '+'(추가)."""

    tag: str
    line: str


def diff_lines(lines1: List[str], lines2: List[str]) -> List[DiffEntry]:
    """LCS 동적 계획법(O(M*N))으로 두 줄 목록의 공통/삭제/추가 줄을 계산한다."""
    m, n = len(lines1), len(lines2)
    dp: List[List[int]] = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if lines1[i] == lines2[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = dp[i + 1][j] if dp[i + 1][j] >= dp[i][j + 1] else dp[i][j + 1]

    entries: List[DiffEntry] = []
    i = j = 0
    while i < m and j < n:
        if lines1[i] == lines2[j]:
            entries.append(DiffEntry(" ", lines1[i]))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            entries.append(DiffEntry("-", lines1[i]))
            i += 1
        else:
            entries.append(DiffEntry("+", lines2[j]))
            j += 1
    while i < m:
        entries.append(DiffEntry("-", lines1[i]))
        i += 1
    while j < n:
        entries.append(DiffEntry("+", lines2[j]))
        j += 1
    return entries


def diff_files(file1_path: str, file2_path: str) -> Tuple[List[DiffEntry], str]:
    """두 UTF-8 텍스트 파일을 읽어 줄 단위 Diff 결과와 요약 문자열을 반환한다."""
    with open(file1_path, "r", encoding="utf-8") as f1:
        lines1 = f1.read().splitlines()
    with open(file2_path, "r", encoding="utf-8") as f2:
        lines2 = f2.read().splitlines()

    entries = diff_lines(lines1, lines2)
    added = deleted = common = 0
    out = [f"--- {file1_path}", f"+++ {file2_path}"]
    for e in entries:
        if e.tag == "+":
            added += 1
        elif e.tag == "-":
            deleted += 1
        else:
            common += 1
        out.append(f"{e.tag} {e.line}")
    out.append(f"Summary: +{added} added, -{deleted} deleted, ={common} unchanged")
    return entries, "\n".join(out)

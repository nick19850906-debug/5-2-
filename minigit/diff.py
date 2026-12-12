# -*- coding: utf-8 -*-
"""
[파일 역할] 보너스 과제 1: LCS(최장 공통 부분 수열) 기반 텍스트 Diff 비교기
======================================================================
[실생활 비유]
- 두 버전의 계약서(file1, file2)를 나란히 놓고 형광펜으로 비교하는 작업입니다.
  1) 두 문서에 똑같이 남아 있는 줄은 그대로 두고 (공통: '  ')
  2) 옛날 문서에만 있고 사라진 줄은 빨간 줄을 긋고 (삭제: '- ')
  3) 새 문서에 새로 추가된 줄은 초록 줄로 표시합니다 (추가: '+ ')
- 이 '가장 많이 겹치는 공통 줄 조합'을 찾는 대표적인 동적 계획법(DP) 알고리즘이
  바로 LCS(Longest Common Subsequence)입니다.
======================================================================
"""

from dataclasses import dataclass
from typing import List, Tuple


# ======================================================================
# [1구역] Diff 결과 한 줄 표현 모델
# ======================================================================
@dataclass
class DiffEntry:
    """줄 단위 비교 결과 한 항목을 표현합니다."""

    tag: str   # " " (공통), "-" (삭제), "+" (추가)
    line: str  # 해당 줄 텍스트 (개행 문자 제거)


# ======================================================================
# [2구역] LCS(최장 공통 부분 수열) 동적 계획법 기반 Diff 알고리즘
# - 시간복잡도: O(M * N) (M, N은 각 파일의 줄 수)
# - 공간복잡도: O(M * N)
# ======================================================================
def diff_lines(lines1: List[str], lines2: List[str]) -> List[DiffEntry]:
    """
    두 줄 목록(lines1 -> lines2)을 LCS DP 테이블로 비교하여
    공통(' '), 삭제('-'), 추가('+') 항목 목록을 반환합니다.
    """
    m = len(lines1)
    n = len(lines2)

    # dp[i][j] = lines1[i:]와 lines2[j:] 사이의 최장 공통 부분 수열 길이
    dp: List[List[int]] = [[0] * (n + 1) for _ in range(m + 1)]

    # 뒤에서부터 앞으로 테이블을 채우면 역추적 시 파일 위->아래 순서로 바로 읽을 수 있습니다.
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if lines1[i] == lines2[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = dp[i + 1][j] if dp[i + 1][j] >= dp[i][j + 1] else dp[i][j + 1]

    # 테이블 역추적(Backtracking): 위(0, 0)에서 아래(m, n)로 이동하며 diff 생성
    entries: List[DiffEntry] = []
    i = 0
    j = 0
    while i < m and j < n:
        if lines1[i] == lines2[j]:
            entries.append(DiffEntry(tag=" ", line=lines1[i]))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            entries.append(DiffEntry(tag="-", line=lines1[i]))
            i += 1
        else:
            entries.append(DiffEntry(tag="+", line=lines2[j]))
            j += 1

    # 남은 삭제 줄 처리
    while i < m:
        entries.append(DiffEntry(tag="-", line=lines1[i]))
        i += 1

    # 남은 추가 줄 처리
    while j < n:
        entries.append(DiffEntry(tag="+", line=lines2[j]))
        j += 1

    return entries


# ======================================================================
# [3구역] 파일 읽기 및 Diff 포맷팅 함수
# ======================================================================
def diff_files(file1_path: str, file2_path: str) -> Tuple[List[DiffEntry], str]:
    """
    두 텍스트 파일을 UTF-8로 읽어 줄 단위 Diff 결과와 보기 좋은 출력 문자열을 반환합니다.
    """
    with open(file1_path, "r", encoding="utf-8") as f1:
        lines1 = f1.read().splitlines()
    with open(file2_path, "r", encoding="utf-8") as f2:
        lines2 = f2.read().splitlines()

    entries = diff_lines(lines1, lines2)

    added = 0
    deleted = 0
    common = 0
    output_lines: List[str] = [
        f"--- {file1_path}",
        f"+++ {file2_path}",
    ]

    for entry in entries:
        if entry.tag == "+":
            added += 1
            output_lines.append(f"+ {entry.line}")
        elif entry.tag == "-":
            deleted += 1
            output_lines.append(f"- {entry.line}")
        else:
            common += 1
            output_lines.append(f"  {entry.line}")

    output_lines.append(f"Summary: +{added} added, -{deleted} deleted, ={common} unchanged")
    return entries, "\n".join(output_lines)

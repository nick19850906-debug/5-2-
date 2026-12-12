# -*- coding: utf-8 -*-
"""
[파일 역할] 보너스 과제 3: 정렬 알고리즘 성능 비교 독립 실행 스크립트
======================================================================
[실생활 비유]
- 같은 택배 상자 더미(100개, 500개, 2000개, 5000개)를 세 명의 기사님
  (병합 정렬 / 퀵 정렬 / 삽입 정렬)에게 똑같이 나눠 주고
  스톱워치로 정리 완료 시간을 측정하는 실험입니다.

[실행 방법 (Windows CMD 기준)]
  1단계: cd C:\\Users\\domod\\5-2-
  2단계: python scripts/benchmark_sort.py
======================================================================
"""

import os
import sys

# 프로젝트 루트를 모듈 검색 경로에 추가
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from minigit.sorting import benchmark_sorting_algorithms


def main() -> None:
    sizes = [100, 500, 1000, 2000, 5000]
    print("=" * 76)
    print("Mini Git - Custom Sorting Algorithms Performance Benchmark")
    print("(No Python sorted() / list.sort() used; verified identical sort order)")
    print("=" * 76)

    rows = benchmark_sorting_algorithms(sizes=sizes, seed=42)
    print(f"{'Input N':>10} | {'Merge Sort (ms)':>16} | {'Quick Sort (ms)':>16} | {'Insertion Sort (ms)':>20}")
    print("-" * 76)
    for row in rows:
        ins = f"{row['insertion_ms']:20.3f}" if row["insertion_ms"] is not None else f"{'skipped (>3000)':>20}"
        print(f"{row['size']:>10} | {row['merge_ms']:>16.3f} | {row['quick_ms']:>16.3f} | {ins}")
    print("=" * 76)
    print("[관찰 포인트]")
    print("- Insertion Sort (O(N^2))는 N이 2배 늘면 실행 시간이 약 4배 급증합니다.")
    print("- Merge Sort / Quick Sort (O(N log N))는 N=5000에서도 수십 ms 내외로 빠릅니다.")


if __name__ == "__main__":
    main()

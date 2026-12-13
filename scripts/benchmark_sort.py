# -*- coding: utf-8 -*-
"""보너스 과제 3: 직접 구현 정렬 3종 입력 크기별 실행 시간 비교."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from minigit.sorting import benchmark_sorting_algorithms


def main() -> None:
    sizes = [100, 500, 1000, 2000, 5000]
    rows = benchmark_sorting_algorithms(sizes=sizes, seed=42)
    print(f"{'Input N':>8} | {'Merge (ms)':>11} | {'Quick (ms)':>11} | {'Insertion (ms)':>15}")
    print("-" * 54)
    for r in rows:
        ins = f"{r['insertion_ms']:15.3f}" if r["insertion_ms"] is not None else f"{'skipped (>3000)':>15}"
        print(f"{r['size']:>8} | {r['merge_ms']:>11.3f} | {r['quick_ms']:>11.3f} | {ins}")


if __name__ == "__main__":
    main()

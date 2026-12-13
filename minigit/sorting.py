# -*- coding: utf-8 -*-
"""직접 구현한 정렬 알고리즘 3종(Merge / Quick / Insertion) 및 성능 벤치마크.

제약 사항 준수: Python 표준 정렬 API(sorted, list.sort) 미사용.
"""

import random
import time
from typing import Any, Callable, Dict, List, Optional, TypeVar

T = TypeVar("T")


def _identity(x: Any) -> Any:
    return x


def _comes_first(left_key: Any, right_key: Any, reverse: bool) -> bool:
    """동률 시 왼쪽 원소를 먼저 선택(<=/>=)해 병합 정렬의 안정성(Stable)을 보장한다."""
    return left_key >= right_key if reverse else left_key <= right_key


def merge_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """병합 정렬: 최선/평균/최악 모두 O(N log N), 공간 O(N), 안정 정렬(Stable)."""
    if len(items) <= 1:
        return list(items)
    key_fn = key if key is not None else _identity
    pairs = [(key_fn(item), item) for item in items]
    return [p[1] for p in _merge_sort_pairs(pairs, reverse)]


def _merge_sort_pairs(pairs: List[tuple], reverse: bool) -> List[tuple]:
    n = len(pairs)
    if n <= 1:
        return pairs
    mid = n // 2
    left = _merge_sort_pairs(pairs[:mid], reverse)
    right = _merge_sort_pairs(pairs[mid:], reverse)
    merged: List[tuple] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if _comes_first(left[i][0], right[j][0], reverse):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    if i < len(left):
        merged.extend(left[i:])
    if j < len(right):
        merged.extend(right[j:])
    return merged


def _median_of_three(a: Any, b: Any, c: Any) -> Any:
    if (a <= b <= c) or (c <= b <= a):
        return b
    if (b <= a <= c) or (c <= a <= b):
        return a
    return c


def quick_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """퀵 정렬(3-way 분할 + 반복 스택): 평균 O(N log N), 최악 O(N^2), 불안정 정렬."""
    n = len(items)
    if n <= 1:
        return list(items)
    key_fn = key if key is not None else _identity
    arr = [(key_fn(item), item) for item in items]
    stack: List[tuple] = [(0, n - 1)]

    while stack:
        low, high = stack.pop()
        if low >= high:
            continue
        mid = (low + high) // 2
        pivot = _median_of_three(arr[low][0], arr[mid][0], arr[high][0])
        lt, i, gt = low, low, high
        while i <= gt:
            ck = arr[i][0]
            if (ck > pivot) if reverse else (ck < pivot):
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif (ck < pivot) if reverse else (ck > pivot):
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1
        if (lt - 1 - low) > (high - (gt + 1)):
            if low < lt - 1:
                stack.append((low, lt - 1))
            if gt + 1 < high:
                stack.append((gt + 1, high))
        else:
            if gt + 1 < high:
                stack.append((gt + 1, high))
            if low < lt - 1:
                stack.append((low, lt - 1))
    return [p[1] for p in arr]


def insertion_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """삽입 정렬: 최선 O(N), 평균/최악 O(N^2), 안정 정렬(Stable)."""
    key_fn = key if key is not None else _identity
    arr = [(key_fn(item), item) for item in items]
    for i in range(1, len(arr)):
        curr = arr[i]
        ck = curr[0]
        j = i - 1
        while j >= 0 and ((arr[j][0] < ck) if reverse else (arr[j][0] > ck)):
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = curr
    return [p[1] for p in arr]


def benchmark_sorting_algorithms(
    sizes: Optional[List[int]] = None,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """보너스 과제 3: 입력 크기별 Merge/Quick/Insertion Sort 실행 시간(ms) 비교."""
    if sizes is None:
        sizes = [100, 500, 2000]
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []

    for size in sizes:
        data = [(rng.randint(1, size * 10), f"u{rng.randint(1, 50)}") for _ in range(size)]
        t0 = time.perf_counter()
        res_m = merge_sort(data, key=lambda x: x[0])
        m_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        res_q = quick_sort(data, key=lambda x: x[0])
        q_ms = (time.perf_counter() - t0) * 1000.0
        assert [x[0] for x in res_q] == [x[0] for x in res_m]

        i_ms: Optional[float] = None
        if size <= 3000:
            t0 = time.perf_counter()
            res_i = insertion_sort(data, key=lambda x: x[0])
            i_ms = (time.perf_counter() - t0) * 1000.0
            assert [x[0] for x in res_i] == [x[0] for x in res_m]

        rows.append({"size": size, "merge_ms": m_ms, "quick_ms": q_ms, "insertion_ms": i_ms})
    return rows

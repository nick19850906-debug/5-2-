# -*- coding: utf-8 -*-
"""
[파일 역할] 직접 구현한 정렬 알고리즘 모음 및 성능 비교(보너스 3)
======================================================================
[제약 사항 준수]
- 이 파일과 전체 프로젝트에서는 Python 표준 정렬 API(sorted, list.sort)를
  단 한 번도 사용하지 않습니다!

[실생활 비유]
1. 병합 정렬 (Merge Sort):
   - 카드 한 뭉치를 반씩 계속 쪼개 1장씩 만든 뒤, 두 묶음의 맨 앞 카드를
     비교하며 크기순으로 깔끔하게 합치는(Merge) 방법입니다.
   - 항상 O(N log N)으로 빠르고, 같은 값의 원래 순서가 보존되는 '안정 정렬'입니다.

2. 퀵 정렬 (Quick Sort):
   - 기준 카드(Pivot)를 하나 뽑아 '기준보다 작은 카드 / 같은 카드 / 큰 카드'
     3더미로 나눈 뒤 각 더미를 정리하는 방법입니다.
   - 평균 O(N log N)으로 실전에서 매우 빠르지만, 최악의 피벗만 걸리면 O(N^2)이 될 수 있으며
     같은 값의 순서가 바뀔 수 있는 '불안정 정렬'입니다.

3. 삽입 정렬 (Insertion Sort):
   - 손에 들고 있는 카드 패에 새 카드를 한 장씩 끼워 넣으며 정리하는 방법입니다.
   - 데이터가 거의 정렬되어 있으면 O(N)이지만, 평균/최악은 O(N^2)이라
     데이터가 커질수록 병합/퀵 정렬과의 성능 격차가 뚜렷하게 드러납니다.
======================================================================
"""

import random
import time
from typing import Any, Callable, Dict, List, Optional, TypeVar

T = TypeVar("T")


# ======================================================================
# [1구역] 비교 헬퍼 함수
# ======================================================================
def _identity(x: Any) -> Any:
    """key 함수가 주어지지 않았을 때 자기 자신을 반환하는 기본 함수입니다."""
    return x


def _should_come_first(left_key: Any, right_key: Any, reverse: bool) -> bool:
    """
    두 키 값을 비교하여 left가 right보다 앞에 와야 하는지 판단합니다.
    - <= / >= 를 사용하여 동률일 때 왼쪽 원소를 먼저 선택하므로
      병합 정렬의 '안정 정렬(Stable Sort)' 성질이 보장됩니다.
    """
    if reverse:
        return left_key >= right_key
    return left_key <= right_key


# ======================================================================
# [2구역] 병합 정렬 (Merge Sort) - 기본 정렬 엔진
# - 시간복잡도: 최선 O(N log N), 평균 O(N log N), 최악 O(N log N)
# - 공간복잡도: O(N)
# - 안정성: 안정 정렬 (Stable)
# ======================================================================
def merge_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """
    병합 정렬(Merge Sort)로 새 정렬 리스트를 반환합니다. (원본 리스트 보존)
    """
    key_fn = key if key is not None else _identity
    n = len(items)
    if n <= 1:
        return list(items)

    # 키 함수를 원소당 1번만 계산하도록 (키, 원소) 쌍으로 묶어 성능을 최적화합니다.
    decorated = [(key_fn(item), item) for item in items]
    sorted_pairs = _merge_sort_pairs(decorated, reverse)
    return [pair[1] for pair in sorted_pairs]


def _merge_sort_pairs(pairs: List[tuple], reverse: bool) -> List[tuple]:
    """분할 정복(Divide & Conquer) 방식으로 (키, 원소) 리스트를 재귀 병합합니다."""
    n = len(pairs)
    if n <= 1:
        return pairs

    mid = n // 2
    left_sorted = _merge_sort_pairs(pairs[:mid], reverse)
    right_sorted = _merge_sort_pairs(pairs[mid:], reverse)
    return _merge_two(left_sorted, right_sorted, reverse)


def _merge_two(left: List[tuple], right: List[tuple], reverse: bool) -> List[tuple]:
    """이미 정렬된 두 리스트(left, right)를 순서대로 합쳐 하나의 정렬 리스트로 만듭니다."""
    merged: List[tuple] = []
    i = 0
    j = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        if _should_come_first(left[i][0], right[j][0], reverse):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    # 남은 꼬리 원소들을 그대로 이어 붙입니다.
    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])
    return merged


# ======================================================================
# [3구역] 퀵 정렬 (Quick Sort) - 3-Way 분할 + 반복 스택 구현
# - 시간복잡도: 평균 O(N log N), 최악 O(N^2)
# - 공간복잡도: O(N) (새 리스트 반환; 제자리 분할 시 스택 O(log N))
# - 안정성: 불안정 정렬 (Unstable)
# ======================================================================
def quick_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """
    퀵 정렬(Quick Sort)로 새 정렬 리스트를 반환합니다.
    - 중간 인덱스 피벗 + 3-way 분할(작음/같음/큼)을 사용하여
      이미 정렬된 입력이나 중복 키가 많은 입력에서도 재귀 한도 오류 없이 안정적으로 동작합니다.
    """
    key_fn = key if key is not None else _identity
    n = len(items)
    if n <= 1:
        return list(items)

    arr = [(key_fn(item), item) for item in items]
    # 재귀 호출 스택 오버플로우를 막기 위해 명시적 스택(리스트)으로 구간을 처리합니다.
    stack: List[tuple] = [(0, n - 1)]

    while stack:
        low, high = stack.pop()
        if low >= high:
            continue

        # 세 지점(처음, 중간, 끝) 중 가운데 값을 피벗으로 골라 최악 케이스 확률을 낮춥니다.
        mid = (low + high) // 2
        pivot_key = _median_of_three_key(arr[low][0], arr[mid][0], arr[high][0])

        # Dutch National Flag (3-way partition):
        # [low..lt-1] 피벗 앞쪽, [lt..gt] 피벗과 같음, [gt+1..high] 피벗 뒤쪽
        lt = low
        i = low
        gt = high

        while i <= gt:
            curr_key = arr[i][0]
            if (curr_key > pivot_key) if reverse else (curr_key < pivot_key):
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif (curr_key < pivot_key) if reverse else (curr_key > pivot_key):
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1

        # 더 큰 구간을 먼저 스택에 넣어 스택 크기를 O(log N) 수준으로 유지합니다.
        left_size = (lt - 1) - low
        right_size = high - (gt + 1)
        if left_size > right_size:
            if low < lt - 1:
                stack.append((low, lt - 1))
            if gt + 1 < high:
                stack.append((gt + 1, high))
        else:
            if gt + 1 < high:
                stack.append((gt + 1, high))
            if low < lt - 1:
                stack.append((low, lt - 1))

    return [pair[1] for pair in arr]


def _median_of_three_key(a: Any, b: Any, c: Any) -> Any:
    """세 값 중 중앙값(median)을 반환하여 퀵 정렬 피벗 품질을 높입니다."""
    if (a <= b <= c) or (c <= b <= a):
        return b
    if (b <= a <= c) or (c <= a <= b):
        return a
    return c


# ======================================================================
# [4구역] 삽입 정렬 (Insertion Sort) - O(N^2) 대조군
# - 시간복잡도: 최선 O(N), 평균 O(N^2), 최악 O(N^2)
# - 공간복잡도: O(N) (복사본 생성 후 제자리 이동)
# - 안정성: 안정 정렬 (Stable)
# ======================================================================
def insertion_sort(
    items: List[T],
    key: Optional[Callable[[T], Any]] = None,
    reverse: bool = False,
) -> List[T]:
    """
    삽입 정렬(Insertion Sort)로 새 정렬 리스트를 반환합니다.
    """
    key_fn = key if key is not None else _identity
    arr = [(key_fn(item), item) for item in items]

    for i in range(1, len(arr)):
        current = arr[i]
        curr_key = current[0]
        j = i - 1

        # 앞쪽 정렬된 구간에서 current가 들어갈 알맞은 자리를 찾을 때까지 한 칸씩 밀어냅니다.
        while j >= 0:
            prev_key = arr[j][0]
            should_shift = (prev_key < curr_key) if reverse else (prev_key > curr_key)
            if should_shift:
                arr[j + 1] = arr[j]
                j -= 1
            else:
                break
        arr[j + 1] = current

    return [pair[1] for pair in arr]


# ======================================================================
# [5구역] 보너스 과제 3: 입력 크기별 정렬 알고리즘 성능 비교 벤치마크
# ======================================================================
def benchmark_sorting_algorithms(
    sizes: Optional[List[int]] = None,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """
    입력 크기(N)에 따라 Merge Sort, Quick Sort, Insertion Sort의 실행 시간(ms)을 측정합니다.

    - 동일한 난수 시드(seed)로 생성한 데이터 복사본을 각 알고리즘에 전달해 공정하게 비교합니다.
    - 모든 알고리즘의 정렬 결과가 완전히 동일한지 교차 검증합니다.
    """
    if sizes is None:
        sizes = [100, 500, 2000]

    rng = random.Random(seed)
    results: List[Dict[str, Any]] = []

    for size in sizes:
        # 커밋 정렬 상황과 유사하게 (타임스탬프 숫자, 작성자 문자열) 튜플 데이터를 생성합니다.
        dataset = [(rng.randint(1, size * 10), f"user_{rng.randint(1, 50)}") for _ in range(size)]

        # 1) Merge Sort 측정
        t0 = time.perf_counter()
        res_merge = merge_sort(dataset, key=lambda x: x[0])
        merge_ms = (time.perf_counter() - t0) * 1000.0

        # 2) Quick Sort 측정
        t0 = time.perf_counter()
        res_quick = quick_sort(dataset, key=lambda x: x[0])
        quick_ms = (time.perf_counter() - t0) * 1000.0

        # 3) Insertion Sort 측정 (N > 3000일 때는 너무 오래 걸리지 않도록 생략 표시)
        insertion_ms: Optional[float] = None
        if size <= 3000:
            t0 = time.perf_counter()
            res_ins = insertion_sort(dataset, key=lambda x: x[0])
            insertion_ms = (time.perf_counter() - t0) * 1000.0
            # 키 기준 정렬 순서 일치 검증
            assert [x[0] for x in res_ins] == [x[0] for x in res_merge]

        # Merge Sort와 Quick Sort 결과 키 순서가 완전히 같은지 검증
        assert [x[0] for x in res_quick] == [x[0] for x in res_merge]

        results.append(
            {
                "size": size,
                "merge_ms": merge_ms,
                "quick_ms": quick_ms,
                "insertion_ms": insertion_ms,
            }
        )

    return results

# -*- coding: utf-8 -*-
"""
[파일 역할] Mini Git 커밋 데이터 모델 및 유일 해시 생성기
======================================================================
[실생활 비유]
- Commit(커밋) 객체는 '사진첩의 사진 한 장'과 같습니다.
  사진 뒷면에는 ① 고유 번호(hash), ② 메모(message), ③ 찍은 사람(author),
  ④ 찍은 시각(timestamp), ⑤ 직전 사진 번호들(parents)이 적혀 있습니다.
- 해시 생성기(generate_unique_hash)는 사진마다 절대 겹치지 않는
  6자리 주민등록번호(예: a1b2c3)를 발급하는 기계입니다.
======================================================================
"""

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
from typing import List, Set


# ======================================================================
# [1구역] Commit 노드 자료구조 정의
# - 미션 필수 필드 5개: hash, message, author, timestamp, parents
# - 보조 필드: seq(같은 초에 생성된 커밋의 생성 순서 보존), branch(생성 당시 브랜치명)
# ======================================================================
@dataclass
class Commit:
    """Mini Git 커밋 그래프의 정점(Node)을 표현하는 클래스입니다."""

    hash: str                                        # 커밋 고유 식별자 (세션 내 중복 불가, 6자리 16진수)
    message: str                                     # 커밋 메시지 (변경 내용 설명)
    author: str                                      # 커밋 작성자 이름
    timestamp: str                                   # 커밋 생성 시각 (예: "2026-12-13 00:15:00")
    parents: List[str] = field(default_factory=list) # 부모 커밋 해시 목록 (최초 커밋: [], 일반: [p1], 머지: [p1, p2])
    seq: int = 0                                     # 같은 초(second)에 여러 커밋이 생겨도 생성 순서를 구분하기 위한 증가 번호
    branch: str = "main"                             # 커밋이 생성된 시점의 브랜치 이름 (로그 표시 참고용)

    def is_merge_commit(self) -> bool:
        """부모 커밋이 2개 이상인 병합(Merge) 커밋인지 여부를 반환합니다."""
        return len(self.parents) >= 2


# ======================================================================
# [2구역] 타임스탬프 및 세션 내 유일 해시 생성 함수
# ======================================================================
def now_timestamp() -> str:
    """현재 시각을 읽기 쉬운 표준 문자열('YYYY-MM-DD HH:MM:SS')로 반환합니다."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def generate_unique_hash(
    message: str,
    author: str,
    timestamp: str,
    parents: List[str],
    seq: int,
    existing_hashes: Set[str],
    length: int = 6,
) -> str:
    """
    커밋 메타데이터를 SHA-1 해시로 변환하여 세션 내 유일한 짧은 해시를 생성합니다.

    [동작 원리]
    1) 메시지, 작성자, 시각, 부모 목록, 순번(seq), 충돌 방지 카운터(nonce)를 하나의 문자열로 합칩니다.
    2) hashlib.sha1()로 40자리 16진수 지문(digest)을 뽑고 앞 6자리만 잘라냅니다.
    3) 만약 우연히 기존 해시 집합(existing_hashes)과 겹치면 nonce를 1씩 늘려가며
       절대 겹치지 않는 해시가 나올 때까지 다시 계산합니다.
    """
    parent_part = ",".join(parents)
    nonce = 0

    while True:
        # 원본 문자열 구성: 같은 메시지로 연속 커밋해도 seq와 nonce 덕분에 서로 다른 해시가 나옵니다.
        raw_payload = f"{seq}|{nonce}|{author}|{timestamp}|{parent_part}|{message}"
        full_digest = hashlib.sha1(raw_payload.encode("utf-8")).hexdigest()
        candidate = full_digest[:length]

        # 해시맵(set) 조회는 평균 O(1)이므로 중복 검사가 매우 빠릅니다.
        if candidate not in existing_hashes:
            return candidate
        nonce += 1

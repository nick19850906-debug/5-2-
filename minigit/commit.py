# -*- coding: utf-8 -*-
"""Commit data model and session-unique short hash generator."""

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
from typing import List, Set


@dataclass
class Commit:
    """DAG 커밋 그래프의 정점(노드) 모델. 필수 5개 필드를 포함한다."""

    hash: str
    message: str
    author: str
    timestamp: str
    parents: List[str] = field(default_factory=list)
    seq: int = 0
    branch: str = "main"

    def is_merge_commit(self) -> bool:
        """부모 커밋이 2개 이상인 병합 커밋인지 반환한다."""
        return len(self.parents) >= 2


def now_timestamp() -> str:
    """현재 시각을 'YYYY-MM-DD HH:MM:SS' 문자열로 반환한다."""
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
    """메타데이터와 증가 순번(seq), nonce를 SHA-1 해시해 세션 내 유일한 6자리 해시를 만든다."""
    parent_part = ",".join(parents)
    nonce = 0
    while True:
        payload = f"{seq}|{nonce}|{author}|{timestamp}|{parent_part}|{message}"
        candidate = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:length]
        if candidate not in existing_hashes:
            return candidate
        nonce += 1

# -*- coding: utf-8 -*-
"""역색인(Inverted Index) 기반 키워드/작성자 고속 검색기."""

from typing import Dict, List, Set

from minigit.commit import Commit


def tokenize_message(message: str) -> List[str]:
    """메시지를 공백 분리(split) + 소문자(lower) 정규화해 중복 제거된 토큰 목록을 반환한다."""
    seen: Set[str] = set()
    tokens: List[str] = []
    for raw in message.split():
        token = raw.lower()
        if token and token not in seen:
            seen.add(token)
            tokens.append(token)
    return tokens


class InvertedIndex:
    """keyword -> commit_hashes, author -> commit_hashes 2종 역색인."""

    def __init__(self) -> None:
        self.keyword_index: Dict[str, List[str]] = {}
        self.author_index: Dict[str, List[str]] = {}

    def clear(self) -> None:
        """저장소 초기화 시 모든 역색인을 비운다."""
        self.keyword_index.clear()
        self.author_index.clear()

    def index_commit(self, commit: Commit) -> None:
        """커밋 추가 시점에 키워드/작성자 역색인을 즉시 O(W)로 갱신한다."""
        for token in tokenize_message(commit.message):
            self.keyword_index.setdefault(token, []).append(commit.hash)

        author_key = commit.author.strip().lower()
        self.author_index.setdefault(author_key, []).append(commit.hash)

    def search_by_keyword(self, query: str) -> List[str]:
        """키워드 역색인 조회. 공백 포함 다중 단어는 포스팅 리스트 교집합으로 후보를 좁힌다."""
        tokens = tokenize_message(query)
        if not tokens:
            return []
        first = self.keyword_index.get(tokens[0])
        if not first:
            return []
        if len(tokens) == 1:
            return list(first)

        result = list(first)
        for token in tokens[1:]:
            postings = self.keyword_index.get(token)
            if not postings:
                return []
            posting_set = set(postings)
            result = [h for h in result if h in posting_set]
            if not result:
                return []
        return result

    def search_by_author(self, author_name: str) -> List[str]:
        """작성자 역색인에서 O(1) 조회로 커밋 해시 목록을 반환한다."""
        author_key = author_name.strip().lower()
        if not author_key:
            return []
        return list(self.author_index.get(author_key, []))

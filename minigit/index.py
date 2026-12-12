# -*- coding: utf-8 -*-
"""
[파일 역할] 역색인(Inverted Index) 기반 고속 커밋 검색기
======================================================================
[실생활 비유]
- 두꺼운 전공 책에서 '그래프'라는 단어가 나오는 페이지를 찾을 때,
  1쪽부터 1000쪽까지 다 넘기며 찾는 것이 '순회 검색(O(N * L))'입니다.
- 반면 책 맨 뒤의 '찾아보기(색인)'에서 '그래프 -> 12쪽, 45쪽, 203쪽'을
  한 번에 보고 바로 펼쳐내는 것이 바로 '역색인(Inverted Index)'입니다.

[지원하는 2종 인덱스]
1) keyword_index: 소문자 단어 -> [해당 단어가 포함된 commit_hash 목록]
2) author_index : 소문자 작성자 -> [해당 작성자의 commit_hash 목록]
======================================================================
"""

from typing import Dict, List, Set

from minigit.commit import Commit


# ======================================================================
# [1구역] 키워드 추출(토큰화) 함수
# ======================================================================
def tokenize_message(message: str) -> List[str]:
    """
    커밋 메시지를 공백 기준으로 분리(split)하고 소문자(lower)로 정규화하여
    중복 제거된 키워드 토큰 목록을 반환합니다.

    예: "Add Login login Feature" -> ["add", "login", "feature"]
    """
    seen: Set[str] = set()
    tokens: List[str] = []
    for raw_token in message.split():
        normalized = raw_token.lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            tokens.append(normalized)
    return tokens


# ======================================================================
# [2구역] InvertedIndex 클래스 정의
# ======================================================================
class InvertedIndex:
    """커밋 메시지의 키워드와 작성자를 역색인으로 관리하는 클래스입니다."""

    def __init__(self) -> None:
        # 1) 키워드 -> 커밋 해시 목록 (삽입 순서 유지)
        self.keyword_index: Dict[str, List[str]] = {}
        # 2) 작성자(소문자 정규화) -> 커밋 해시 목록 (삽입 순서 유지)
        self.author_index: Dict[str, List[str]] = {}

    def clear(self) -> None:
        """저장소 재초기화(INIT) 시 모든 역색인 데이터를 비웁니다."""
        self.keyword_index.clear()
        self.author_index.clear()

    def index_commit(self, commit: Commit) -> None:
        """
        새 커밋이 생성될 때마다 즉시 역색인 2종(keyword, author)을 갱신합니다.
        시간복잡도: O(W) (W = 해당 커밋 메시지의 단어 개수)
        """
        # 1) 키워드 역색인 갱신
        for token in tokenize_message(commit.message):
            if token not in self.keyword_index:
                self.keyword_index[token] = []
            self.keyword_index[token].append(commit.hash)

        # 2) 작성자 역색인 갱신 (대소문자 무관하게 조회할 수 있도록 소문자 키 사용)
        author_key = commit.author.strip().lower()
        if author_key not in self.author_index:
            self.author_index[author_key] = []
        self.author_index[author_key].append(commit.hash)

    def search_by_keyword(self, query: str) -> List[str]:
        """
        역색인을 이용해 키워드가 포함된 커밋 해시 목록을 O(1) ~ O(K)로 반환합니다.
        - 단일 단어 검색: keyword_index[token]을 즉시 반환 (O(1))
        - 공백 포함 다중 단어 검색(예: "add login"):
          각 단어의 포스팅 리스트(해시 목록)를 교집합으로 좁혀 전체 순회 없이 후보를 찾습니다.
        """
        tokens = tokenize_message(query)
        if not tokens:
            return []

        # 첫 번째 토큰의 후보 목록을 가져옵니다. 없으면 즉시 빈 리스트 반환!
        first_postings = self.keyword_index.get(tokens[0])
        if not first_postings:
            return []

        # 단일 단어 검색이면 복사본을 바로 반환 (전체 커밋 순회 0회)
        if len(tokens) == 1:
            return list(first_postings)

        # 다중 단어 검색이면 나머지 토큰들의 포스팅 리스트와 교집합을 구합니다.
        result_hashes = list(first_postings)
        for token in tokens[1:]:
            postings = self.keyword_index.get(token)
            if not postings:
                return []
            posting_set = set(postings)
            result_hashes = [h for h in result_hashes if h in posting_set]
            if not result_hashes:
                return []

        return result_hashes

    def search_by_author(self, author_name: str) -> List[str]:
        """
        작성자 역색인을 이용해 특정 작성자의 커밋 해시 목록을 O(1) 해시 조회로 반환합니다.
        """
        author_key = author_name.strip().lower()
        if not author_key:
            return []
        return list(self.author_index.get(author_key, []))

# 항목 2: 설계 및 코드 구조 이해 (5문항)

## 2-1. 커밋 저장소 / 브랜치 / HEAD / 사용자 분리 및 책임
- **비유**: 도서관의 책 창고(`CommitGraph`), 색인 카드 서랍(`InvertedIndex`), 사서 데스크(`MiniGitRepository`)로 역할을 나눴습니다.
- **답변**:
  - `Commit` (`commit.py`): 커밋 1개의 5개 필수 필드(`hash`, `message`, `author`, `timestamp`, `parents`) 보관
  - `CommitGraph` (`graph.py`): `dict` 해시맵으로 커밋 `O(1)` 조회, 부모-자식 연결, DAG 사이클 차단
  - `InvertedIndex` (`index.py`): `keyword_index`, `author_index` 2종 역색인 전담
  - `MiniGitRepository` (`repository.py`): `branches`, `current_branch`(HEAD), `current_user` 상태 관리 및 명령 조율
  - `parser.py`: 공백·따옴표 CLI 파싱 분리

## 2-2. 커밋 hash 고속 조회 구조 및 중복·충돌 방지
- **비유**: 아파트 동·호수 명부(해시맵)에서 호수만 알면 바로 찾는 구조입니다.
- **답변**: "`commits: dict[str, Commit]` 해시맵을 사용해 해시 조회가 평균 `O(1)`입니다. 중복 방지는 2중으로 걸었습니다. 생성 시(`commit.py`) 메타데이터+증가 순번(`seq`)+`nonce`로 SHA-1 6자리를 만들고 기존 해시 집합과 겹치면 `nonce`를 늘려 유일성을 100% 보장하며, 저장 시(`graph.py`)에도 중복 해시를 `ValueError`로 차단합니다."

## 2-3. 역색인(author/keyword) 갱신 시점 및 방식
- **비유**: 도서관에 새 책이 들어오는 즉시 찾아보기 수첩에 단어와 저자를 적어 두는 방식입니다.
- **답변**: "갱신 시점은 `COMMIT` 또는 `MERGE`로 새 커밋이 추가되는 즉시(Write-time)입니다. `index_commit()`에서 메시지를 공백 분리(`split()`)·소문자(`lower()`)·중복 제거해 `keyword_index`에 추가하고, 소문자 정규화된 작성자를 `author_index`에 추가합니다. `INIT` 시에는 `clear()`로 함께 초기화해 일관성을 유지합니다."

## 2-4. `LOG`, `PATH`, `ANCESTORS` 탐색 로직 재사용 구조
- **비유**: CLI 매니저가 직접 계산하지 않고, 탐색 전용 도구함(`traversal.py`)에서 함수를 꺼내 쓰는 구조입니다.
- **답변**: "`topological_sort_commits(graph)`, `shortest_path(graph, s, e)`, `get_ancestors(graph, h)`를 순수 함수로 분리해 `CommitGraph` 인터페이스에만 의존하게 만들었습니다. CLI 입출력이나 브랜치 상태와 무관하므로 테스트나 외부 모듈에서도 그대로 재사용할 수 있습니다."

## 2-5. 주요 함수/클래스 docstring 및 주석 기준
- **답변**: "단순 문법 설명이 아니라 **역할, 시간복잡도, 예외 조건, 핵심 알고리즘 의도** 중심으로 작성했습니다. 예를 들어 병합 정렬의 `<=` 비교가 안정 정렬을 보장하는 이유나, 최단 경로의 동률 처리 규칙을 docstring에 명확히 기록했습니다."

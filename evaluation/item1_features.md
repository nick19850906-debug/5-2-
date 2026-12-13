# 항목 1: 핵심 기능 동작 정리 (6문항)

## 1-1. `INIT <user_name>` 초기화
- **비유**: 새 공책을 펼치고 기본 목차(`main`), 책갈피(`HEAD = main`), 주인 이름(`current_user`)을 적는 단계입니다.
- **답변**: "`INIT "Alice"`를 실행하면 기존 메모리 데이터를 초기화하고 `main` 브랜치와 `HEAD`를 설정한 뒤 현재 작성자를 `Alice`로 지정합니다." (`minigit/repository.py` `init()`)

## 1-2. `BRANCH <name>` 생성 → `SWITCH <name>` 전환 → `COMMIT` 반영
- **비유**: 현재 위치에 새 색깔 책갈피를 하나 더 꽂고(`BRANCH`), 그 책갈피로 옮긴 뒤(`SWITCH`) 새 페이지를 쓰면(`COMMIT`) 그 책갈피만 앞으로 한 칸 이동합니다.
- **답변**: "브랜치는 커밋 해시를 가리키는 이름표(`branches[name]`)입니다. `SWITCH`로 `current_branch`를 바꾼 뒤 `COMMIT`하면 기존 브랜치는 그대로 두고 새 브랜치 포인터만 최신 커밋으로 갱신됩니다."

## 1-3. `LOG`의 "부모가 자식보다 먼저" 출력
- **비유**: 족보에서 할아버지 → 아버지 → 나 순서로 항상 부모가 먼저 나오도록 줄 세우는 것입니다.
- **답변**: "진입차수 기반 위상 정렬(Kahn's Algorithm)로 구현했습니다. 분기나 2-부모 머지 커밋이 있어도 모든 부모가 출력된 뒤에만 자식이 출력됩니다." (`minigit/traversal.py` `topological_sort_commits()`)

## 1-4. `PATH <a> <b>` 최단 경로 및 `No path`
- **비유**: 지하철 노선도에서 최소 정거장 수를 찾고, 연결되지 않은 섬이면 `No path`를 알려주는 것입니다.
- **답변**: "커밋-부모 연결을 무방향 간선으로 보고 BFS로 최소 간선 경로를 찾습니다. 동률이면 `hash1->hash2->...` 사전순 최소 경로를 선택하고, 도달 불가 시 `No path`를 출력합니다."
- **`No path` 시연**: `init "Alice"` → `branch orphan` → `commit "A"` → `switch orphan` → `commit "B"` → `path <A> <B>`

## 1-5. `ANCESTORS <hash>` 모든 조상 탐색
- **비유**: 족보에서 나를 기준으로 시조까지 모든 조상을 빠짐없이 찾아 올라가는 것입니다.
- **답변**: "대상 커밋의 `parents`부터 부모 방향 BFS로 끝까지 탐색하며, `visited` 집합으로 머지 다이아몬드 구조에서의 중복 방문을 막습니다." (`minigit/traversal.py` `get_ancestors()`)

## 1-6. `SEARCH` 2종 및 `LOG --sort-by=date|author`
- **비유**: 검색은 책 맨 뒤 찾아보기(역색인), 정렬은 내장 기계 없이 직접 만든 병합 정렬 카드 정리기입니다.
- **답변**: "`SEARCH <keyword>`와 `SEARCH --author=<name>`은 역색인에서 바로 후보를 꺼내고, `LOG --sort-by=date|author`는 직접 구현한 `merge_sort`에 비교 기준(`key`)만 바꿔 정렬합니다."

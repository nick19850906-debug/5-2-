# Mini Git — CLI 기반 버전 관리 프로그램 (코디세이 미션 5-2)

Python 표준 정렬 API(`sorted()`, `list.sort()`)와 그래프 전용 라이브러리 없이 **DAG 커밋 그래프 · 위상 정렬 · 무방향 BFS 최단 경로 · 조상 탐색 · 역색인 · 직접 구현 정렬 3종 · LCS Diff**를 구현한 CLI(REPL) 기반 Mini Git입니다.

---

## 실행 방법 (Windows CMD 기준)

```cmd
cd C:\Users\domod\5-2-
python main.py
```

자동 검증 · 단위 테스트 · 정렬 성능 비교:
```cmd
cd C:\Users\domod\5-2-
python scripts\evaluate-mission.py
python -m unittest discover -s tests -v
python scripts\benchmark_sort.py
```

---

## 프로젝트 구조

```text
5-2-/
├── main.py                         # CLI REPL 진입점 (mini-git> 프롬프트)
├── minigit/
│   ├── commit.py                   # Commit 모델(5개 필수 필드) 및 SHA-1 기반 유일 해시 생성
│   ├── graph.py                    # DAG 커밋 저장소 (dict O(1) 조회 + 사이클/중복 차단)
│   ├── traversal.py                # 위상 정렬(Kahn), 최단 경로(무방향 BFS+DP), 조상 탐색(BFS)
│   ├── index.py                    # 역색인 (keyword -> hashes, author -> hashes)
│   ├── sorting.py                  # 직접 구현 정렬 3종 (Merge / Quick / Insertion) + 벤치마크
│   ├── diff.py                     # [보너스 1] LCS DP 기반 줄 단위 텍스트 Diff
│   ├── parser.py                   # Windows 경로 안전 따옴표 인식 CLI 파서
│   └── repository.py               # 브랜치/HEAD/사용자 상태 관리 및 명령어 실행 엔진
├── evaluation/                     # 평가 항목 1~4 (20문항) 핵심 정리
│   ├── item1_features.md           # 항목 1: 기본 기능 동작 및 시연
│   ├── item2_structure.md          # 항목 2: 설계 및 모듈 책임 분리
│   ├── item3_algorithms.md         # 항목 3: DAG · 위상 정렬 · BFS · 정렬 · 역색인 원리
│   └── item4_advanced.md           # 항목 4: 확장성 병목 · 방향 변경 · 우선순위 위상 정렬 · 해시 비교
├── docs/
│   ├── evaluation-script.md        # 1:1 라이브 시연 대본
│   └── samples/                    # DIFF 비교용 샘플 파일 (v1.txt, v2.txt)
├── scripts/
│   ├── evaluate-mission.py         # AST 금지 API 검사 + 전체 요구사항 자동 채점기
│   └── benchmark_sort.py           # [보너스 3] 정렬 알고리즘 성능 비교 스크립트
└── tests/
    └── test_minigit.py             # 단위 테스트 + AST 제약 검증 + REPL 통합 테스트
```

---

## 지원 명령어 (대소문자 무시, 공백 인자는 따옴표 사용)

| 분류 | 명령어 | 설명 |
| :--- | :--- | :--- |
| 저장소/브랜치 | `INIT <user_name>` | 저장소 초기화, `main` 브랜치 및 `HEAD`, 작성자 설정 |
| | `BRANCH <branch_name>` | 현재 `HEAD` 커밋을 가리키는 새 브랜치 생성 |
| | `SWITCH <branch_name>` | `HEAD`를 지정 브랜치로 전환 |
| | `COMMIT <message>` | 현재 `HEAD`를 부모로 새 커밋 생성 및 역색인 갱신 |
| 로그/탐색 | `LOG` | Kahn 위상 정렬로 부모 커밋이 항상 자식보다 먼저 출력 |
| | `LOG --sort-by=date\|author` | 직접 구현한 `merge_sort`로 날짜/작성자 기준 정렬 |
| | `PATH <commit1> <commit2>` | 무방향 최단 경로(동률 시 `h1->h2->...` 사전순 최소, 없으면 `No path`) |
| | `ANCESTORS <commit_hash>` | 도달 가능한 모든 조상 커밋을 중복 없이 출력 |
| 역색인 검색 | `SEARCH <keyword>` | 키워드 역색인 고속 검색 (다중 키워드 교집합 지원) |
| | `SEARCH --author=<name>` | 작성자 역색인 고속 검색 |
| 보너스 3종 | `DIFF <file1> <file2>` | 직접 구현한 LCS DP 줄 단위 비교 (`+` / `-` / ` `) |
| | `MERGE <branch_name>` | 현재/대상 브랜치 HEAD를 2개 부모로 갖는 merge commit 생성 |
| | `BENCHMARK [n1 n2 ...]` | Merge / Quick / Insertion Sort 실행 시간 비교 |
| 종료/편의 | `USER <name>`, `STATUS`, `EXIT`/`QUIT` | 작성자 변경, 상태 요약, REPL 종료 |

---

## 핵심 이론 요약 (과제 목표 5항목)

1. **DAG 구조**: 커밋은 과거 부모만 참조하므로 순환이 불가하고, 머지 커밋은 부모가 2개여서 트리가 아닌 DAG입니다.
2. **위상 정렬(`LOG`)**: `in_degree = 부모 수`로 두고 0인 루트부터 출력하며 자식의 진입차수를 감소시키는 Kahn 알고리즘을 사용합니다.
3. **최단 경로(`PATH`) & 조상(`ANCESTORS`)**: 가중치 1 무방향 그래프에서 BFS(`O(V+E)`) + 거리 레벨별 사전순 최소 DP로 최단 경로를 구하고, 부모 방향 BFS + `visited` 집합으로 모든 조상을 수집합니다.
4. **직접 구현 정렬**: `LOG --sort-by` 기본 엔진은 **병합 정렬(`merge_sort`)**로 평균·최악 모두 `O(N log N)`이며 동률 순서를 보존하는 **안정 정렬(Stable)**입니다. (퀵 정렬 평균 `O(N log N)` / 최악 `O(N^2)` 불안정, 삽입 정렬 `O(N^2)` 안정)
5. **역색인(`InvertedIndex`)**: 커밋 시 공백 분리·소문자 정규화로 `keyword_index`와 `author_index`를 갱신하여, 순회 검색 `O(N * L)` 대신 `O(1 + K)`로 검색합니다.

---

## 보너스 3: 정렬 알고리즘 성능 실측 (Python 3.12, seed=42)

| Input N | Merge Sort (ms) | Quick Sort (ms) | Insertion Sort (ms) |
| ---: | ---: | ---: | ---: |
| 100 | 0.161 | 0.114 | 0.233 |
| 500 | 0.926 | 0.683 | 6.559 |
| 1,000 | 1.971 | 1.695 | 24.683 |
| 2,000 | 5.070 | 3.357 | 101.383 |
| 5,000 | 12.325 | 9.770 | skipped (>3000) |

- N이 1,000에서 2,000으로 2배 증가할 때 Insertion Sort(`O(N^2)`)는 약 4.1배 증가하는 반면, Merge/Quick Sort(`O(N log N)`)는 약 2배 수준으로 유지됩니다.

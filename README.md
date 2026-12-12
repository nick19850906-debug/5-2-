# Mini Git — 파일 변경 이력을 기록하는 CLI 프로그램 (코디세이 미션 5-2)

Git의 핵심 자료구조(**DAG 커밋 그래프**, **역색인**)와 알고리즘(**위상 정렬**, **BFS 최단 경로 및 조상 탐색**, **직접 구현한 정렬 알고리즘**, **LCS Diff**)을 외부 그래프 라이브러리와 Python 내장 정렬 API(`sorted()`, `list.sort()`) 없이 순수 Python 3.10+로 구현한 CLI(REPL) 기반 Mini Git입니다.

---

## 1. 실행 방법

### 개발 환경
- Python 3.10 이상 (검증 환경: Python 3.12.10, Windows)
- 외부 패키지 의존성 없음 (표준 라이브러리 기본 자료형 `list`, `dict`, `set`, `hashlib`, `datetime`, `time`, `os`, `sys`만 사용)

### 프로그램 실행 (Windows CMD 기준)
```cmd
cd C:\Users\domod\5-2-
python main.py
```

### 자동 검증 및 테스트 실행
```cmd
cd C:\Users\domod\5-2-
python -m unittest discover -s tests -v
python scripts/evaluate-mission.py
python scripts/benchmark_sort.py
```

---

## 2. 프로젝트 구조

알고리즘 로직(그래프/탐색/인덱싱/정렬/Diff)을 독립 모듈로 분리해 가독성과 테스트 용이성을 높였습니다.

```text
5-2-/
├── main.py                      # CLI REPL 엔트리 포인트 (`mini-git>` 프롬프트)
├── minigit/
│   ├── __init__.py              # 패키지 공개 API
│   ├── commit.py                # Commit 노드 모델(5개 필수 필드) & SHA-1 기반 세션 유일 해시 생성
│   ├── graph.py                 # DAG 커밋 그래프 저장소 (해시맵 O(1) 조회 + 사이클 차단)
│   ├── traversal.py             # 위상 정렬(Kahn), 무방향 최단 경로(BFS+DP), 조상 탐색(BFS)
│   ├── index.py                 # 역색인 (keyword -> commit_hashes, author -> commit_hashes)
│   ├── sorting.py               # 직접 구현 정렬 3종 (Merge / Quick / Insertion) + 성능 벤치마크
│   ├── diff.py                  # [보너스 1] LCS DP 기반 줄 단위 텍스트 Diff
│   └── repository.py            # 명령어 파서(따옴표/옵션 지원) 및 MiniGit 저장소 실행 엔진
├── tests/
│   └── test_minigit.py          # 필수·보너스·AST 금지 API 검사·REPL E2E 단위 테스트
├── scripts/
│   ├── evaluate-mission.py      # 미션 5-2 전 항목(12/12) 자동 채점 스크립트
│   └── benchmark_sort.py        # [보너스 3] 정렬 알고리즘 성능 비교 단독 실행 스크립트
├── docs/
│   ├── evaluation-script.md     # 퍼실리테이터 1:1 평가 발표 대본 및 라이브 시연 시나리오
│   ├── evaluation-qa-guide.md   # 평가표 항목 1~4 (20문항) 쉬운 말하기 완벽 답변집
│   └── samples/                 # DIFF 시연용 샘플 텍스트 파일 (v1.txt, v2.txt)
└── README.md
```

---

## 3. 지원 명령어 및 CLI 규칙

- **대소문자 무시**: `INIT`, `init`, `Init` 모두 동일하게 동작합니다.
- **공백 포함 인자**: 따옴표(`"..."` 또는 `'...'`)로 감싸 입력합니다. (예: `COMMIT "Add login feature"`, `SEARCH --author="Alice Kim"`)
- **표준 에러 메시지**: `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`

| 구분 | 명령어 | 설명 |
| :--- | :--- | :--- |
| **저장소/브랜치** | `INIT <user_name>` | 저장소 초기화, `main` 브랜치 및 `HEAD` 설정, 현재 작성자 설정 |
| | `BRANCH <branch_name>` | 현재 `HEAD` 커밋을 가리키는 새 브랜치 생성 |
| | `SWITCH <branch_name>` | `HEAD`를 지정한 브랜치로 전환 |
| | `COMMIT <message>` | 현재 `HEAD`를 부모로 하는 새 커밋 생성 및 역색인 즉시 갱신 |
| **로그/탐색** | `LOG` | **위상 정렬** 기반으로 부모 커밋이 항상 자식 커밋보다 먼저 출력 |
| | `LOG --sort-by=date\|author` | 직접 구현한 **병합 정렬(Merge Sort)**로 시각 또는 작성자 기준 정렬 |
| | `PATH <commit1> <commit2>` | 무방향 최단 경로 탐색(동률 시 `hash1->hash2->...` 사전순 최소, 없으면 `No path`) |
| | `ANCESTORS <commit_hash>` | 해당 커밋에서 도달 가능한 모든 조상 커밋을 중복 없이 출력 |
| **검색 (역색인)** | `SEARCH <keyword>` | 키워드 역색인으로 커밋 고속 검색 (공백 포함 다중 키워드 교집합 지원) |
| | `SEARCH --author=<name>` | 작성자 역색인으로 특정 작성자의 커밋 고속 검색 |
| **보너스 과제** | `DIFF <file1> <file2>` | **[보너스 1]** 직접 구현한 LCS DP로 두 파일의 공통/삭제/추가 줄 비교 |
| | `MERGE <branch_name>` | **[보너스 2]** 현재 `HEAD`와 대상 브랜치 `HEAD`를 2개 부모로 갖는 merge commit 생성 |
| | `BENCHMARK [n1 n2 ...]` | **[보너스 3]** Merge / Quick / Insertion Sort의 입력 크기별 실행 시간 비교 |
| **편의/종료** | `USER <user_name>` / `STATUS` / `HELP` | 작성자 변경 / 저장소 요약 조회 / 도움말 출력 |
| | `EXIT` / `QUIT` | REPL 종료 |

### 실행 예시
```text
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice
mini-git> commit "Initial commit"
[main e4a1b2] Initial commit
mini-git> branch feature
Created branch: feature
mini-git> switch feature
Switched to branch: feature
mini-git> commit "Add login feature"
[feature 9c3d4f] Add login feature
mini-git> switch main
Switched to branch: main
mini-git> commit "Add payment feature"
[main 7f2a8c] Add payment feature
mini-git> merge feature
[main 3b6e1d] Merge branch 'feature' into main (parents: 7f2a8c, 9c3d4f)
mini-git> log
commit e4a1b2 (Alice, 2026-12-13 00:15:00) [main]
Initial commit
commit 9c3d4f (Alice, 2026-12-13 00:15:01) [feature]
Add login feature
commit 7f2a8c (Alice, 2026-12-13 00:15:02) [main]
Add payment feature
commit 3b6e1d (Alice, 2026-12-13 00:15:03) [main] (merge: 7f2a8c + 9c3d4f)
Merge branch 'feature' into main
mini-git> path e4a1b2 3b6e1d
Path: e4a1b2 -> 7f2a8c -> 3b6e1d
mini-git> search "login"
Found 1 commit:
- 9c3d4f: Add login feature (Alice, 2026-12-13 00:15:01)
mini-git> quit
Bye!
```

---

## 4. 핵심 자료구조 및 알고리즘 해설 (과제 목표 5항목)

### ① Git의 커밋 구조가 왜 DAG(방향성 비순환 그래프)인가?
- **방향성(Directed)**: 각 커밋은 `parents` 리스트로 직전 부모 커밋(0개, 1개, 또는 머지 시 2개)을 참조합니다.
- **비순환(Acyclic)**: 새 커밋은 오직 생성 시점에 이미 존재하는 과거 커밋만 부모로 가리킬 수 있으므로 시간 역행(순환, Cycle)이 불가능합니다.
- **트리가 아닌 DAG인 이유**: `MERGE` 커밋은 부모를 2개 가지므로 분기했던 브랜치가 다시 합류하는 다이아몬드 구조가 만들어집니다.
- `CommitGraph`([`minigit/graph.py`](minigit/graph.py))는 `dict[str, Commit]` 해시맵으로 $O(1)$ 조회를 제공하며, `add_commit()`에서 해시 중복 및 순환 생성을 명시적으로 차단합니다.

```mermaid
flowchart LR
    C1["Initial commit (parents: [])"] --> C2["Add login feature [feature]"]
    C1 --> C3["Add payment feature [main]"]
    C2 --> C4["Merge commit (parents: C3, C2)"]
    C3 --> C4
```

### ② "부모가 먼저 출력되는 로그(`LOG`)" — Kahn's Algorithm 위상 정렬
- [`minigit/traversal.py`](minigit/traversal.py)의 `topological_sort_commits()`는 `부모 -> 자식` 방향 그래프에서 각 커밋의 진입차수(`in_degree = 부모 수`)를 계산합니다.
- 진입차수가 0인 루트 커밋부터 출력하고, 출력된 커밋의 자식들의 진입차수를 1씩 감소시켜 0이 된(= 모든 부모가 이미 출력 완료된) 자식만 준비 큐(`ready`)에 넣습니다.
- 따라서 분기 및 2-부모 머지 커밋이 섞여 있어도 **모든 부모 커밋이 자식 커밋보다 먼저 출력**됨이 보장됩니다.

### ③ 두 커밋 간 최단 경로(`PATH`) 및 모든 조상 탐색(`ANCESTORS`)
- **최단 경로 (`shortest_path`)**:
  - 커밋-부모 간선을 무방향 간선으로 간주하고, 가중치가 모두 1이므로 **BFS**로 각 노드까지의 최단 거리 `dist[v]`를 구합니다 ($O(V + E)$).
  - 최단 경로가 여러 개일 때 `"hash1->hash2->..."` 문자열이 사전순으로 가장 작은 경로를 선택하기 위해, 거리 레이어 `d = 0..target_dist` 순서로 최단 간선(`dist[u] + 1 == dist[v]`)만 따라가며 각 노드까지의 사전순 최소 경로 문자열을 DP로 갱신합니다.
  - 도달 불가능한 경우 `None`을 반환하고 CLI에서 `No path`를 출력합니다.
- **모든 조상 탐색 (`get_ancestors`)**:
  - 대상 커밋의 `parents`에서 시작해 부모 방향 간선으로 **BFS**를 수행합니다 ($O(V + E)$).
  - `visited` 집합으로 머지 다이아몬드 구조에서의 중복 방문을 방지합니다.

### ④ 직접 구현 정렬 알고리즘: 시간복잡도와 안정 정렬 여부
- `sorted()`, `list.sort()`를 전면 금지하고 [`minigit/sorting.py`](minigit/sorting.py)에 3종의 정렬 알고리즘을 직접 구현했습니다. (`tests/test_minigit.py`의 AST 정적 분석으로 금지 API 0건 검증)

| 알고리즘 | 최선 | 평균 | 최악 | 공간복잡도 | 안정 정렬 여부 | 비고 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Merge Sort (병합 정렬)** | $O(N \log N)$ | $O(N \log N)$ | $O(N \log N)$ | $O(N)$ | **안정 (Stable)** | `LOG --sort-by=date\|author` 기본 엔진 |
| **Quick Sort (퀵 정렬)** | $O(N \log N)$ | $O(N \log N)$ | $O(N^2)$ | $O(\log N)$ 스택 | 불안정 (Unstable) | 3-way 분할 + Median-of-Three + 반복 스택 |
| **Insertion Sort (삽입 정렬)** | $O(N)$ | $O(N^2)$ | $O(N^2)$ | $O(N)$ (복사본) | **안정 (Stable)** | $O(N^2)$ 대조군 |

- **안정 정렬을 기본 채택한 이유**: `LOG --sort-by=author` 수행 시 동일 작성자의 커밋들이 기존 상대 순서(생성 순번)를 깨뜨리지 않고 깔끔하게 유지되기 때문입니다.

### ⑤ 역색인(Inverted Index) 원리와 순회 검색 대비 속도 비교
- [`minigit/index.py`](minigit/index.py)의 `InvertedIndex`는 커밋 생성 시점에 메시지를 공백 기준 분리(`split()`) 후 소문자(`lower()`) 정규화하여 두 해시맵에 색인합니다:
  - `keyword_index`: `keyword -> [commit_hash, ...]`
  - `author_index`: `author_lower -> [commit_hash, ...]`
- **시간복잡도 비교** (전체 커밋 수 $N$, 평균 메시지 길이 $L$, 검색 결과 수 $K$):
  - **순회 검색**: 모든 커밋 메시지를 처음부터 끝까지 검사 → **$O(N \cdot L)$**
  - **역색인 검색**: 해시맵 키 조회로 후보 해시 목록을 즉시 반환 → **$O(1 + K)$** (다중 키워드 시 포스팅 리스트 교집합)

---

## 5. 보너스 과제 3종 구현 및 실측 벤치마크

1. **`DIFF <file1> <file2>`**: 외부 `difflib` 없이 동적 계획법(DP) 기반 **LCS(Longest Common Subsequence)** 알고리즘([`minigit/diff.py`](minigit/diff.py))을 직접 구현해 공통(`  `), 삭제(`- `), 추가(`+ `) 줄과 요약을 출력합니다.
2. **`MERGE <branch_name>`**: 현재 브랜치 `HEAD`와 대상 브랜치 `HEAD`를 2개 부모로 갖는 merge commit을 생성하며, `LOG`(위상 정렬), `PATH`, `ANCESTORS`가 모두 다중 부모 DAG에서 정상 동작합니다.
3. **정렬 알고리즘 성능 비교 (`BENCHMARK` / `python scripts/benchmark_sort.py`)**:

실측 결과 (Python 3.12.10, 동일 난수 시드 `seed=42`, 결과 일치 교차 검증 통과):

| 입력 크기 $N$ | Merge Sort (ms) | Quick Sort (ms) | Insertion Sort (ms) |
| ---: | ---: | ---: | ---: |
| 100 | 0.161 | 0.114 | 0.233 |
| 500 | 0.926 | 0.683 | 6.559 |
| 1,000 | 1.971 | 1.695 | 24.683 |
| 2,000 | 5.070 | 3.357 | 101.383 |
| 5,000 | 12.325 | 9.770 | skipped (>3000) |

- $N$이 1,000에서 2,000으로 2배 증가할 때 **Insertion Sort**는 $24.68\text{ ms} \to 101.38\text{ ms}$로 **약 4.1배** 증가($O(N^2)$)하는 반면, **Merge Sort / Quick Sort**는 약 2배 수준($O(N \log N)$)으로 완만하게 증가함을 직접 확인할 수 있습니다.

# 코디세이 미션 5-2: 1:1 라이브 시연 대본

## 1. 시작 인사 (20초)
> "Python 내장 정렬(`sorted`, `list.sort`)과 그래프 라이브러리 없이 DAG 커밋 그래프, Kahn 위상 정렬, 무방향 BFS 최단 경로, 역색인, 직접 구현 정렬 3종, 그리고 보너스 3종(`DIFF`, `MERGE`, `BENCHMARK`)까지 구현한 Mini Git을 발표하겠습니다."

## 2. 라이브 시연 명령어 (Windows CMD)
```cmd
cd C:\Users\domod\5-2-
python main.py
```

`mini-git>` 프롬프트에 순서대로 입력:
```text
init "Alice"
commit "Initial commit"
branch feature
switch feature
commit "Add login feature"
user "Bob"
commit "Fix login bug"
switch main
commit "Add payment feature"
merge feature
log
log --sort-by=author
log --sort-by=date
search "login"
search --author=Bob
diff docs/samples/v1.txt docs/samples/v2.txt
benchmark 100 500 2000
quit
```
*(시연 팁: `log`에 출력된 해시 2개로 `path <h1> <h2>`와 `ancestors <머지해시>`도 바로 시연합니다.)*

## 3. 자동 검증 명령어 (마무리)
```cmd
cd C:\Users\domod\5-2-
python scripts\evaluate-mission.py
python -m unittest discover -s tests -v
```

## 4. 항목별 상세 답변 바로가기
- [항목 1: 핵심 기능 동작](../evaluation/item1_features.md)
- [항목 2: 설계 및 코드 구조](../evaluation/item2_structure.md)
- [항목 3: 자료구조·알고리즘 원리](../evaluation/item3_algorithms.md)
- [항목 4: 확장성·트레이드오프 심화](../evaluation/item4_advanced.md)

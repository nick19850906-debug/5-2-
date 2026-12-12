# -*- coding: utf-8 -*-
"""
[파일 역할] Mini Git CLI(REPL) 프로그램 진입점 (엔트리 포인트)
======================================================================
[실생활 비유]
- 이 파일(main.py)은 카페의 '주문 카운터'입니다.
- 손님이 `mini-git>` 프롬프트에 명령을 입력할 때마다 주문을 받아
  주방(MiniGitRepository)으로 전달하고, 완성된 결과를 화면에 출력합니다.
- `exit` 또는 `quit`을 입력하면 영업을 종료합니다.

[실행 방법 (Windows CMD 기준)]
  1단계: cd C:\\Users\\domod\\5-2-
  2단계: python main.py
======================================================================
"""

import sys
from typing import Optional

from minigit.repository import MiniGitRepository


# ======================================================================
# [1구역] 대화형 REPL 루프 실행 함수
# ======================================================================
def run_repl(repo: Optional[MiniGitRepository] = None) -> None:
    """
    `mini-git> ` 프롬프트를 띄워 사용자 명령을 반복 입력받고 실행합니다.
    - Ctrl+C / EOF(파이프 입력 종료)에도 오류 없이 깔끔하게 종료됩니다.
    """
    if repo is None:
        repo = MiniGitRepository()

    # Windows 터미널에서 한글/UTF-8 입출력이 깨지지 않도록 인코딩을 안전하게 설정합니다.
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    while True:
        try:
            line = input("mini-git> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        should_exit, output = repo.execute_command(line)
        if output:
            print(output)
        if should_exit:
            break


# ======================================================================
# [2구역] 프로그램 시작 지점
# ======================================================================
if __name__ == "__main__":
    run_repl()

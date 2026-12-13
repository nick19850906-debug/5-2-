# -*- coding: utf-8 -*-
"""Mini Git CLI(REPL) 진입점. 실행: python main.py"""

import sys
from typing import Optional

from minigit.repository import MiniGitRepository


def run_repl(repo: Optional[MiniGitRepository] = None) -> None:
    """mini-git> 프롬프트에서 명령을 반복 입력받아 실행한다."""
    if repo is None:
        repo = MiniGitRepository()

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


if __name__ == "__main__":
    run_repl()

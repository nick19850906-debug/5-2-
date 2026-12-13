# -*- coding: utf-8 -*-
"""Windows 경로(\\) 안전 따옴표 인식 CLI 명령어 토크나이저."""

from typing import List, Optional


def parse_command_line(line: str) -> List[str]:
    """공백·따옴표("..."/'...')·옵션(--author="Alice Kim")을 토큰으로 분리한다.

    닫히지 않은 따옴표가 있으면 ValueError를 발생시킨다.
    """
    tokens: List[str] = []
    current: List[str] = []
    in_quote: Optional[str] = None
    started = False

    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quote is not None:
            if ch == "\\" and i + 1 < n and line[i + 1] == in_quote:
                current.append(line[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
                i += 1
                continue
            current.append(ch)
            i += 1
        else:
            if ch in ('"', "'"):
                in_quote = ch
                started = True
                i += 1
            elif ch.isspace():
                if started:
                    tokens.append("".join(current))
                    current = []
                    started = False
                i += 1
            else:
                current.append(ch)
                started = True
                i += 1

    if in_quote is not None:
        raise ValueError("Unclosed quote")
    if started:
        tokens.append("".join(current))
    return tokens

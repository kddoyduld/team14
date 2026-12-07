"""Lexer"""
from dataclasses import dataclass

@dataclass
class Token:
    """Token"""
    text: str
    line: int
    col: int

def tokenize(source):
    """Tokenize"""
    tokens = []
    i, line, col = 0, 1, 1          # i: index in the string; line, col: for humans
    while i < len(source):
        ch = source[i]
        if ch == "\n":
            i, line, col = i + 1, line + 1, 1
            continue
        if ch in " \t\r":
            i, col = i + 1, col + 1
            continue
        if ch == "#":               # skip a comment up to the end of the line
            while i < len(source) and source[i] != "\n":
                i, col = i + 1, col + 1
            continue
        if source.startswith("->", i):
            text = "->"
        elif source.startswith(":=", i):
            text = ":="
        elif ch in "~&()+=.,[]":
            text = ch
        elif ch.isdigit():          # a numeral: 0, 2, 17
            j = i
            while j < len(source) and source[j].isdigit():
                j += 1
            text = source[i:j]
        elif ch.isalpha():          # a name: keep reading letters, digits, _
            j = i
            while j < len(source) and (source[j].isalnum() or source[j] == "_"):
                j += 1
            text = source[i:j]
        else:
            raise ValueError(f"SyntaxError at {line}:{col}: unknown character {ch!r}")
        tokens.append(Token(text, line, col))
        i, col = i + len(text), col + len(text)
    tokens.append(Token("EOF", line, col))
    return tokens

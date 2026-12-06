"""Сигнатура: які функції й предикати оголошено і з якою арністю.

Файл із доведенням починається з рядків на кшталт
    functions: 0, S/1, +/2
    predicates: =/2
Число після `/` це кількість аргументів; символ без `/` має арність 0.
Змінні (Var) не оголошуються: константа це Func без аргументів.

Помилки сигнатури це помилки у файлі, а не в доведенні, тому prover.py
має завершуватись з кодом 2.
"""
from __future__ import annotations

from syntax_tree import (
    Eq, ForAll, Exists, Func, Implies, Var, Not, And
)


class SignatureError(Exception):
    """Невідомий символ або неправильна кількість аргументів."""


def parse_symbol_list(text: str) -> dict[str, int]:
    """'0, S/1, +/2' -> {'0': 0, 'S': 1, '+': 2}."""
    symbols: dict[str, int] = {}
    for item in text.split(","):
        item = item.strip()
        if not item:
            continue
        name, slash, arity = item.rpartition("/")
        if not slash:                     
            name, arity = item, "0"
        if not name or not arity.isdigit():
            raise SignatureError(f"Неправильне оголошення символу: '{item}'")
        if name in symbols:
            raise SignatureError(f"Символ '{name}' оголошено двічі")
        symbols[name] = int(arity)
    return symbols


class Signature:
    """Оголошені функції та предикати: імʼя -> арність."""

    def __init__(self, functions: dict[str, int], predicates: dict[str, int] | None = None):
        self.functions = dict(functions)
        self.predicates = dict(predicates or {})

    @classmethod
    def from_text(cls, functions: str, predicates: str = "") -> "Signature":
        """Із текстів після `functions:` і `predicates:` ('0, S/1, +/2', '=/2')."""
        return cls(parse_symbol_list(functions), parse_symbol_list(predicates))

    def check_term(self, t) -> None:
        """Кидає SignatureError, якщо в терми є невідомий символ."""
        match t:
            case Var():
                return
            case Func(name=n, args=args):
                if n not in self.functions:
                    raise SignatureError(f"Невідома функція або константа: '{n}'")
                if len(args) != self.functions[n]:
                    raise SignatureError(
                        f"'{n}' має {self.functions[n]} аргум., а передано {len(args)}"
                    )
                for a in args:
                    self.check_term(a)
            case _:
                raise TypeError(f"Невідомий терм: {t!r}")

    def check_formula(self, f) -> None:
        """Кидає SignatureError, якщо в формулі є невідомий символ."""
        match f:
            case Eq(left=l, right=r):      
                self.check_term(l)
                self.check_term(r)
            case Implies(left=l, right=r):
                self.check_formula(l)
                self.check_formula(r)
            case ForAll(body=b):
                self.check_formula(b)
            case Exists(var=x, body=b):
                self.check_formula(b)
            case Not(arg=a):
                self.check_formula(a)
            case And(left=l, right=r):
                self.check_formula(l)
                self.check_formula(r)
            case _:
                raise TypeError(f"Невідома формула: {f!r}")

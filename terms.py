"""Робота зі змінними й підстановками: free_vars, substitute, alpha_equal.

Працює з класами з syntax_tree.py: Var, Func, Eq, Implies, ForAll.
Нові класи формул (Not, And, Or, Iff, Exists, ...) треба додати в кожну
з функцій нижче окремим `case`, поки їх немає в syntax_tree.py, вони
викликають TypeError.

Жодна функція не змінює вхідні об'єкти: усе будується заново.
"""
from __future__ import annotations

from syntax_tree import Eq, ForAll, Exists, Func, Implies, Var, Not, And


# ------------------------------------------------------------ free_vars
def term_vars(t) -> set[str]:
    """Імена всіх змінних терма (у термах немає кванторів, тож усі вільні)."""
    match t:
        case Var(name=n):
            return {n}
        case Func(args=args):
            return set().union(*(term_vars(a) for a in args))
        case _:
            raise TypeError(f"Невідомий терм: {t!r}")


def free_vars(f) -> set[str]:
    """Імена вільних змінних формули (не зв'язаних жодним квантором)."""
    match f:
        case Eq(left=l, right=r):
            return term_vars(l) | term_vars(r)
        case Implies(left=l, right=r):
            return free_vars(l) | free_vars(r)
        case ForAll(var=x, body=b):
            return free_vars(b) - {x}
        case _:
            raise TypeError(f"Невідома формула: {f!r}")
        case Not(arg=a):
            return free_vars(a)
        case And(left=l, right=r):
            return free_vars(l) | free_vars(r)
        case Exists(var=x, body=b):
            return free_vars(b) - {x}


# ----------------------------------------------------------- substitute
def substitute_term(t, mapping: dict):
    """Одночасно замінює змінні терма за mapping {імʼя: терм}."""
    match t:
        case Var(name=n):
            return mapping.get(n, t)
        case Func(name=n, args=args):
            return Func(n, [substitute_term(a, mapping) for a in args])
        case _:
            raise TypeError(f"Невідомий терм: {t!r}")


def _fresh_name(base: str, avoid: set[str]) -> str:
    """Свіже імʼя base', base'', ... якого немає в avoid."""
    name = base + "'"
    while name in avoid:
        name += "'"
    return name


def substitute(f, mapping: dict):
    """Одночасна підстановка термів замість вільних змінних формули.

    mapping: {імʼя змінної: терм}, наприклад {'x': Func('0', [])}.
    Зв'язані змінні не змінюються. Якщо терм містить змінну, яку захопив би
    квантор, зв'язану змінну перейменовують на свіжу (x -> x'), тож змінюється
    лише імʼя зв'язаної змінної, а не зміст формули.
    """
    if not mapping:
        return f
    match f:
        case Eq(left=l, right=r):
            return Eq(substitute_term(l, mapping), substitute_term(r, mapping))
        case Implies(left=l, right=r):
            return Implies(substitute(l, mapping), substitute(r, mapping))
        case ForAll(var=x, body=b):
            inner = {k: v for k, v in mapping.items() if k != x}  # x зв'язана
            if not inner:
                return f
            body_free = free_vars(b)
            incoming: set[str] = set()
            for k, v in inner.items():
                if k in body_free:  # важливі лише змінні, що справді зустрічаються
                    incoming |= term_vars(v)
            if x in incoming:  # квантор захопив би змінну: перейменовуємо x
                fresh = _fresh_name(x, incoming | body_free | set(inner))
                b = substitute(b, {x: Var(fresh)})
                x = fresh
            return ForAll(x, substitute(b, inner))
        case Not(arg=a):
            return Not(substitute(a, mapping))

        case And(left=l, right=r):
            return And(substitute(l, mapping),
                       substitute(r, mapping))
        
        case Exists(var=x, body=b):
            inner = {k: v for k, v in mapping.items() if k != x}
            if not inner:
                return f
        
            body_free = free_vars(b)
            incoming = set()
        
            for k, v in inner.items():
                if k in body_free:
                    incoming |= term_vars(v)
        
            if x in incoming:
                fresh = _fresh_name(
                    x, incoming | body_free | set(inner)
                )
                b = substitute(b, {x: Var(fresh)})
                x = fresh
        
            return Exists(x, substitute(b, inner))
        case _:
            raise TypeError(f"Невідома формула: {f!r}")


def substitute_var(f, var: str, t):
    """Зручна обгортка: заміна однієї змінної var на терм t."""
    return substitute(f, {var: t})


# ---------------------------------------------------------- alpha_equal
def _last_index(stack: list[str], name: str) -> int:
    """Індекс найвнутрішнього квантора, що зв'язує name, або -1."""
    for i in range(len(stack) - 1, -1, -1):
        if stack[i] == name:
            return i
    return -1


def _eq(f, g, lb: list[str], rb: list[str]) -> bool:
    match (f, g):
        case (Var(name=a), Var(name=b)):
            i, j = _last_index(lb, a), _last_index(rb, b)
            if i == -1 and j == -1:
                return a == b          # вільні в обох: імена мають збігатись
            return i == j              # зв'язані тим самим кванторем
        case (Func(name=n1, args=a1), Func(name=n2, args=a2)):
            return (n1 == n2 and len(a1) == len(a2)
                    and all(_eq(x, y, lb, rb) for x, y in zip(a1, a2)))
        case (Eq(left=l1, right=r1), Eq(left=l2, right=r2)):
            return _eq(l1, l2, lb, rb) and _eq(r1, r2, lb, rb)
        case (Implies(left=l1, right=r1), Implies(left=l2, right=r2)):
            return _eq(l1, l2, lb, rb) and _eq(r1, r2, lb, rb)
        case (ForAll(var=x, body=b1), ForAll(var=y, body=b2)):
            return _eq(b1, b2, lb + [x], rb + [y])
        case (Not(arg=a), Not(arg=b)):
            return _eq(a, b, lb, rb)
        case (And(left=l1, right=r1), And(left=l2, right=r2)):
            return (_eq(l1, l2, lb, rb) and _eq(r1, r2, lb, rb))
        case (Exists(var=x, body=b1), Exists(var=y, body=b2)):
            return _eq(b1, b2, lb + [x], rb + [y])
        case _:
            return False


def alpha_equal(f, g) -> bool:
    """Чи рівні формули (або терми) з точністю до імен зв'язаних змінних."""
    return _eq(f, g, [], [])

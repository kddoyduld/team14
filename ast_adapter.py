"""
Єдине місце, яке знає структуру AST з syntax_tree.py.
"""

from dataclasses import dataclass

from syntax_tree import (
    Var, Func, Eq, Implies, ForAll, Ex, Not, And
)


Path = tuple


class RuleError(Exception):
    """Помилка застосування правила."""


@dataclass(frozen=True)
class Match:
    path: Path
    subst: dict
    bound: frozenset


def is_var(e):
    return isinstance(e, Var)


def is_binder(e):
    return isinstance(e, (ForAll, Exists))


def binder_kind(e):
    if isinstance(e, ForAll):
        return "forall"
    if isinstance(e, Exists):
        return "exists"
    raise TypeError("Вузол не є квантором")


def make_binder(kind, var, body):
    if kind == "forall":
        return ForAll(var, body)
    if kind == "exists":
        return Exists(var, body)
    raise ValueError(f"Невідомий тип квантора: {kind}")


def is_eq(e):
    return isinstance(e, Eq)


def shape(e):
    """Тип вузла без урахування його дочірніх елементів."""

    if isinstance(e, Var):
        return ("var", e.name)

    if isinstance(e, Func):
        return ("func", e.name, len(e.args))

    if isinstance(e, Eq):
        return ("eq",)

    if isinstance(e, Implies):
        return ("implies",)

    if isinstance(e, ForAll):
        return ("forall",)

    if isinstance(e, Exists):
        return ("exists",)

    if isinstance(e, Not):
        return ("not",)

    if isinstance(e, And):
        return ("and",)

    raise TypeError(
        f"Невідомий вузол AST: {type(e).__name__}"
    )


def children(e):
    if isinstance(e, Var):
        return []

    if isinstance(e, Func):
        return list(e.args)

    if isinstance(e, (Eq, Implies, And)):
        return [e.left, e.right]

    if isinstance(e, Not):
        return [e.arg]

    if is_binder(e):
        return [e.body]

    raise TypeError(
        f"Невідомий вузол AST: {type(e).__name__}"
    )


def rebuild(e, kids):
    if isinstance(e, Var):
        return e

    if isinstance(e, Func):
        return Func(e.name, list(kids))

    if isinstance(e, Eq):
        return Eq(kids[0], kids[1])

    if isinstance(e, Implies):
        return Implies(kids[0], kids[1])

    if isinstance(e, And):
        return And(kids[0], kids[1])

    if isinstance(e, Not):
        return Not(kids[0])

    if is_binder(e):
        return make_binder(
            binder_kind(e), e.var, kids[0]
        )

    raise TypeError(
        f"Невідомий вузол AST: {type(e).__name__}"
    )


def get_at(e, path):
    for i in path:
        e = children(e)[i]
    return e


def replace_at(e, path, new):
    if not path:
        return new

    kids = children(e)
    kids[path[0]] = replace_at(
        kids[path[0]], path[1:], new
    )

    return rebuild(e, kids)

"""
rules.py — правила логічного виведення.

Кожне правило: check_<назва>(step, facts, axioms) -> True / False
    step   — поточний крок (Step)
    facts  — вже доведені кроки: {номер: формула}
    axioms — аксіоми: {'A1': формула, ...}
"""

from logic.syntax_tree import Eq, Implies
from logic.terms import alpha_equal
from logic.induction import check_induction

def check_axiom(step, facts, axioms):
    """Крок збігається з аксіомою. Приклад: 1. 0 = 0  by axiom A1"""
    name = step.refs[0]
    if name not in axioms:
        return False
    return step.formula == axioms[name]

def check_mp(step, facts, axioms):
    """З A і A -> B випливає B. Приклад: 3. B  by mp 1, 2"""
    a = facts.get(step.refs[0])
    impl = facts.get(step.refs[1])
    return (isinstance(impl, Implies)
            and impl.left == a
            and impl.right == step.formula)

def check_refl(step, facts, axioms):
    """Будь-що дорівнює собі: t = t. Приклад: 5. S(0) = S(0)  by refl"""
    f = step.formula
    return isinstance(f, Eq) and f.left == f.right

RULES = {
    'axiom': check_axiom,
    'mp': check_mp,
    'refl': check_refl,
}

# ============================================================
# Додаткові правила: симетричність, транзитивність, конгруентність
# ============================================================

from logic.ast_adapter import Func, RuleError, is_eq
from logic.terms import alpha_equal

def symm(h):
    """З a = b отримуємо b = a."""

    if not is_eq(h):
        raise RuleError("symm: очікується a = b")

    return Eq(h.right, h.left)


def trans(h1, h2):
    """З a = b та b = c отримуємо a = c."""

    if not (is_eq(h1) and is_eq(h2)):
        raise RuleError(
            "trans: обидва факти мають бути рівностями"
        )

    if not alpha_equal(h1.right, h2.left):
        raise RuleError(
            "trans: середні члени не збігаються "
            "(з точністю до α)"
        )

    return Eq(h1.left, h2.right)


def congr(name, eqs):
    """
    a1=b1, ..., an=bn =>
    f(a1,...,an) = f(b1,...,bn).
    """

    if not eqs:
        raise RuleError(
            "congr: потрібна хоча б одна рівність"
        )

    if not all(is_eq(h) for h in eqs):
        raise RuleError(
            "congr: усі аргументи мають бути рівностями"
        )

    left = Func(
        name,
        [h.left for h in eqs]
    )

    right = Func(
        name,
        [h.right for h in eqs]
    )

    return Eq(left, right)

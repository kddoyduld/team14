"""
rules.py — правила логічного виведення.

Кожне правило: check_<назва>(step, facts, axioms) -> True / False
    step   — поточний крок (Step)
    facts  — вже доведені кроки: {номер: формула}
    axioms — аксіоми: {'A1': формула, ...}
"""

from syntax_tree import Eq, Implies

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

"""induction.py — перевірка кроку математичної індукції."""
from logic.syntax_tree import ForAll, Func, Implies, Var
from logic.terms import alpha_equal, substitute_var


def check_induction(step, facts, axioms):
    """
    Перевіряє крок індукції:
        N. forall x. P(x)  by induction base_step, ind_step
    Де:
        base_step — крок із базою P(0)
        ind_step  — крок із переходом P(n) -> P(S(n)) (або forall n. (P(n) -> P(S(n))))
    """
    if not isinstance(step.formula, ForAll) or len(step.refs) != 2:
        return False

    base = facts.get(step.refs[0])
    ind_step = facts.get(step.refs[1])
    if base is None or ind_step is None:
        return False

    x = step.formula.var
    P = step.formula.body

    if isinstance(ind_step, ForAll):
        n = ind_step.var
        impl = ind_step.body
    else:
        n = x
        impl = ind_step

    if not isinstance(impl, Implies):
        return False

    expected_base = substitute_var(P, x, Func("0", []))
    expected_left = substitute_var(P, x, Var(n))
    expected_right = substitute_var(P, x, Func("S", [Var(n)]))

    return (
        alpha_equal(base, expected_base)
        and alpha_equal(impl.left, expected_left)
        and alpha_equal(impl.right, expected_right)
    )

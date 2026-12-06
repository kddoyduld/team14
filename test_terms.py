import random

import pytest

from logic.syntax_tree import Eq, ForAll, Func, Implies, Var
from logic.terms import alpha_equal, free_vars, substitute, substitute_var, term_vars

ZERO = Func("0", [])


def S(t):
    return Func("S", [t])


def plus(a, b):
    return Func("+", [a, b])


x, y, z = Var("x"), Var("y"), Var("z")


# ------------------------------------------------------------ free_vars
def test_free_vars_basic():
    assert free_vars(Eq(plus(x, ZERO), x)) == {"x"}
    assert free_vars(Eq(ZERO, ZERO)) == set()


def test_free_vars_quantifier_binds():
    assert free_vars(ForAll("x", Eq(x, y))) == {"y"}
    assert free_vars(ForAll("x", ForAll("y", Eq(plus(x, y), x)))) == set()


def test_free_vars_shadowing():
    f = Implies(Eq(x, x), ForAll("x", Eq(x, y)))
    assert free_vars(f) == {"x", "y"}


# ----------------------------------------------------------- substitute
def test_substitute_simple():
    f = Eq(plus(x, ZERO), x)
    assert substitute_var(f, "x", S(ZERO)) == Eq(plus(S(ZERO), ZERO), S(ZERO))


def test_substitute_simultaneous():
    # інакше x:=y, y:=x дало б однакові змінні
    f = Eq(x, y)
    assert substitute(f, {"x": y, "y": x}) == Eq(y, x)


def test_substitute_skips_bound():
    f = ForAll("x", Eq(x, y))
    assert substitute_var(f, "x", ZERO) == f


def test_substitute_does_not_mutate():
    f = Eq(plus(x, ZERO), x)
    substitute_var(f, "x", ZERO)
    assert f == Eq(plus(x, ZERO), x)


def test_substitute_avoids_capture():
    f = ForAll("y", Eq(x, y))            # forall y. x = y
    g = substitute_var(f, "x", y)        # x := y не має зробити forall y. y = y
    assert not alpha_equal(g, ForAll("y", Eq(y, y)))
    assert alpha_equal(g, ForAll("z", Eq(y, z)))
    assert free_vars(g) == {"y"}


def test_inst_axiom_a2():
    # A2: forall x. forall y. x + S(y) = S(x + y); inst [x:=2, y:=1]
    two, one = S(S(ZERO)), S(ZERO)
    body = Eq(plus(x, S(y)), S(plus(x, y)))
    result = substitute(body, {"x": two, "y": one})
    assert result == Eq(plus(two, S(one)), S(plus(two, one)))


# ---------------------------------------------------------- alpha_equal
def test_alpha_equal_renamed_bound():
    assert alpha_equal(ForAll("x", Eq(x, x)), ForAll("y", Eq(y, y)))


def test_alpha_equal_distinguishes():
    assert not alpha_equal(ForAll("x", Eq(x, y)), ForAll("x", Eq(x, z)))      # різні вільні
    assert not alpha_equal(ForAll("x", Eq(x, x)), Eq(x, x))                    # різна структура
    assert not alpha_equal(ForAll("x", ForAll("y", Eq(x, y))),
                           ForAll("x", ForAll("y", Eq(y, x))))                 # порядок зв'язування
    assert not alpha_equal(ForAll("x", Eq(x, y)), ForAll("y", Eq(y, y)))      # вільна y стала б зв'язаною


def test_alpha_equal_works_on_terms():
    assert alpha_equal(plus(x, ZERO), plus(x, ZERO))
    assert not alpha_equal(plus(x, ZERO), plus(y, ZERO))


# ------------------------------------------------- випадкові властивості
def random_term(depth, names):
    if depth == 0 or random.random() < 0.4:
        return Var(random.choice(names)) if random.random() < 0.7 else ZERO
    if random.random() < 0.5:
        return S(random_term(depth - 1, names))
    return plus(random_term(depth - 1, names), random_term(depth - 1, names))


def random_formula(depth, names):
    r = random.random()
    if depth == 0 or r < 0.3:
        return Eq(random_term(2, names), random_term(2, names))
    if r < 0.6:
        return Implies(random_formula(depth - 1, names), random_formula(depth - 1, names))
    return ForAll(random.choice(names), random_formula(depth - 1, names))


@pytest.mark.parametrize("seed", range(200))
def test_random_properties(seed):
    random.seed(seed)
    names = ["x", "y", "z"]
    f = random_formula(3, names)
    assert alpha_equal(f, f)
    # тотожна підстановка нічого не змінює (з точністю до імен)
    assert alpha_equal(substitute(f, {n: Var(n) for n in names}), f)
    # точна формула для вільних змінних після підстановки
    mapping = {"x": random_term(2, names), "y": random_term(2, names)}
    expected = free_vars(f) - set(mapping)
    for k, v in mapping.items():
        if k in free_vars(f):
            expected |= term_vars(v)
    assert free_vars(substitute(f, mapping)) == expected

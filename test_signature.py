import pytest

from logic.signature import Signature, SignatureError, parse_symbol_list
from logic.syntax_tree import Eq, ForAll, Func, Implies, Var

ZERO = Func("0", [])
x, y = Var("x"), Var("y")


def plus(a, b):
    return Func("+", [a, b])


def test_parse_symbol_list():
    assert parse_symbol_list("0, S/1, +/2") == {"0": 0, "S": 1, "+": 2}
    assert parse_symbol_list("=/2") == {"=": 2}


def test_parse_symbol_list_errors():
    with pytest.raises(SignatureError):
        parse_symbol_list("S/1, S/2")
    with pytest.raises(SignatureError):
        parse_symbol_list("S/x")


def test_signature_checks():
    sig = Signature.from_text("0, S/1, +/2", "=/2")
    sig.check_formula(Eq(plus(x, ZERO), x))
    with pytest.raises(SignatureError):
        sig.check_formula(Eq(Func("*", [x, y]), x))        # невідома функція
    with pytest.raises(SignatureError):
        sig.check_formula(Eq(Func("S", [x, y]), x))        # неправильна арність


def test_signature_checks_nested_and_quantified():
    sig = Signature.from_text("0, S/1, +/2", "=/2")
    f = ForAll("x", Implies(Eq(plus(x, ZERO), x), Eq(Func("S", [plus(x, y)]), x)))
    sig.check_formula(f)
    bad = ForAll("x", Eq(Func("S", [Func("?", [x])]), x))   # невідомий символ глибоко всередині
    with pytest.raises(SignatureError):
        sig.check_formula(bad)

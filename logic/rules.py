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

# ============================================================
# Правило rewrite: переписування за рівністю
# Приклад кроку:  2. a + 0 = a  by rewrite A1, 1
#   A1 — рівність (аксіома або крок), 1 — крок, у якому переписуємо
# ============================================================
import itertools

from logic.syntax_tree import ForAll, Var
from logic.terms import term_vars, substitute, substitute_term
from logic.ast_adapter import is_binder, children, replace_at


def _fact(ref, facts, axioms):
    """Посилання: число -> доведений крок, рядок -> аксіома."""
    return facts.get(ref) if isinstance(ref, int) else axioms.get(ref)


_ids = itertools.count()


def _open(fact):
    """forall x y. L = R  ->  ({'?x_0','?y_1'}, L[..] = R[..]) зі свіжими змінними шаблону."""
    pvars = set()
    while isinstance(fact, ForAll):
        name = f"?{fact.var}_{next(_ids)}"
        pvars.add(name)
        fact = substitute(fact.body, {fact.var: Var(name)})
    return pvars, fact


def _match(pat, e, pvars, subst):
    """Односторонній збіг термів: змінні pvars шаблону можна підставляти."""
    if isinstance(pat, Var):
        if pat.name in pvars:
            if pat.name in subst:
                return subst if alpha_equal(subst[pat.name], e) else None
            return {**subst, pat.name: e}
        return subst if (isinstance(e, Var) and e.name == pat.name) else None
    if not (isinstance(e, Func) and e.name == pat.name
            and len(e.args) == len(pat.args)):
        return None
    for p, x in zip(pat.args, e.args):
        subst = _match(p, x, pvars, subst)
        if subst is None:
            return None
    return subst


def rewrite_matches(target, lhs, pvars):
    """Усі місця (шлях, підстановка, зв'язані змінні), де терм lhs збігається в формулі
    target. Терми, що містять змінну квантора НАД ними, пропускаємо (як rw у Lean)."""
    found = []

    def walk(e, path, bound):
        if isinstance(e, (Var, Func)) and not (term_vars(e) & bound):
            s = _match(lhs, e, pvars, {})
            if s is not None:
                found.append((path, s, bound))
        if is_binder(e):
            walk(e.body, path + (0,), bound | {e.var})
        else:
            for i, c in enumerate(children(e)):
                walk(c, path + (i,), bound)

    walk(target, (), frozenset())
    return found


def _rewrites(target, lhs, rhs, pvars):
    """Усі можливі результати rw: для кожного збігу фіксуємо підстановку й
    переписуємо всі входження, α-рівні першому."""
    ms = rewrite_matches(target, lhs, pvars)
    for _, subst, _ in ms:
        if any(p in term_vars(rhs) and p not in subst for p in pvars):
            continue
        inst_l = substitute_term(lhs, subst)
        inst_r = substitute_term(rhs, subst)
        result, ok = target, True
        for path, s, bound in ms:
            if not alpha_equal(substitute_term(lhs, s), inst_l):
                continue
            if term_vars(inst_r) & bound:      # захопило б зв'язану змінну
                ok = False
                break
            result = replace_at(result, path, inst_r)
        if ok:
            yield result


def check_rewrite(step, facts, axioms):
    """Переписування за рівністю (в обидва боки)."""
    if len(step.refs) != 2:
        return False
    equation = _fact(step.refs[0], facts, axioms)
    target = _fact(step.refs[1], facts, axioms)
    if equation is None or target is None:
        return False
    pvars, body = _open(equation)
    if not is_eq(body):
        return False
    for lhs, rhs in ((body.left, body.right), (body.right, body.left)):
        if isinstance(lhs, Var) and lhs.name in pvars:
            continue                        # шаблон-змінна збігається з усім
        for result in _rewrites(target, lhs, rhs, pvars):
            if alpha_equal(result, step.formula):
                return True
    return False


RULES['rewrite'] = check_rewrite

# ============================================================
# Решта правил D: symm, trans, congr, inst, gen, witness, obtain
# Дописати В КІНЕЦЬ rules.py ПІСЛЯ блоку з rewrite (потрібні _fact та імпорти звідти).
# ============================================================
from logic.syntax_tree import Ex
from logic.terms import free_vars


def check_symm(step, facts, axioms):
    """З a = b випливає b = a. Приклад: 4. c = a  by symm 3"""
    if len(step.refs) != 1:
        return False
    h = _fact(step.refs[0], facts, axioms)
    try:
        return alpha_equal(step.formula, symm(h))
    except RuleError:
        return False


def check_trans(step, facts, axioms):
    """З a = b і b = c випливає a = c. Приклад: 3. a = c  by trans 1, 2"""
    if len(step.refs) != 2:
        return False
    h1 = _fact(step.refs[0], facts, axioms)
    h2 = _fact(step.refs[1], facts, axioms)
    try:
        return alpha_equal(step.formula, trans(h1, h2))
    except RuleError:
        return False


def check_congr(step, facts, axioms):
    """З a = b випливає f(..a..) = f(..b..).
    Приклад: 5. S(a) = S(c)  by congr 3
    Посилання потрібні лише для тих аргументів, що відрізняються зліва й справа,
    і йдуть у порядку аргументів; однакові аргументи рахуються як t = t."""
    f = step.formula
    if not (is_eq(f) and isinstance(f.left, Func) and isinstance(f.right, Func)):
        return False
    left, right = f.left, f.right
    if left.name != right.name or len(left.args) != len(right.args):
        return False
    differ = [i for i, (x, y) in enumerate(zip(left.args, right.args))
              if not alpha_equal(x, y)]
    hyps = [_fact(r, facts, axioms) for r in step.refs]
    if len(hyps) != len(differ):
        return False
    it = iter(hyps)
    eqs = [next(it) if i in differ else Eq(a, a)
           for i, a in enumerate(left.args)]
    try:
        return alpha_equal(f, congr(left.name, eqs))
    except RuleError:
        return False


def check_inst(step, facts, axioms):
    """З forall x. P(x) отримуємо P(t).
    Приклад: 3. 2 + 0 = 2  by inst A1 [x:=2]
    Ключі підстановки йдуть у порядку ведучих forall (часткова інстанціація можлива)."""
    if len(step.refs) != 1 or not step.subst:
        return False
    cur = _fact(step.refs[0], facts, axioms)
    remaining = set(step.subst)
    while remaining:
        if not isinstance(cur, ForAll) or cur.var not in remaining:
            return False
        remaining.discard(cur.var)
        cur = cur.body
    return alpha_equal(step.formula, substitute(cur, step.subst))


def check_gen(step, facts, axioms):
    """З P(x) отримуємо forall x. P(x).
    Приклад: 2. forall x. x + 0 = x  by gen 1
    Умова «x не вільна в активних припущеннях» поки порожня: припущень (assume) ще немає."""
    f = step.formula
    if len(step.refs) != 1 or not isinstance(f, ForAll):
        return False
    h = _fact(step.refs[0], facts, axioms)
    return h is not None and alpha_equal(f.body, h)


def check_witness(step, facts, axioms):
    """З P(t) отримуємо exists x. P(x).
    Приклад: 2. exists x. x + 0 = x  by witness 1 [x:=a]"""
    f = step.formula
    if (len(step.refs) != 1 or not isinstance(f, Ex)
            or not step.subst or set(step.subst) != {f.var}):
        return False
    h = _fact(step.refs[0], facts, axioms)
    return h is not None and alpha_equal(substitute(f.body, step.subst), h)


def check_obtain(step, facts, axioms):
    """З exists x. P(x) отримуємо P(c), де c — нова змінна.
    Приклад: 2. c + 0 = c  by obtain 1 [x:=c]
    c не має бути вільною в жодному попередньому факті чи аксіомі."""
    if len(step.refs) != 1 or not step.subst or len(step.subst) != 1:
        return False
    h = _fact(step.refs[0], facts, axioms)
    if not isinstance(h, Ex):
        return False
    new = step.subst.get(h.var)
    if not isinstance(new, Var):
        return False
    for known in list(facts.values()) + list(axioms.values()):
        if new.name in free_vars(known):
            return False
    return alpha_equal(step.formula, substitute(h.body, step.subst))


RULES.update({
    'symm': check_symm,
    'trans': check_trans,
    'congr': check_congr,
    'inst': check_inst,
    'gen': check_gen,
    'witness': check_witness,
    'obtain': check_obtain,
})

# x, y, n
class Var:
    """
    Змінна: x, y, n.
    Приклад: Var('x')
    """
    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return isinstance(other, Var) and self.name == other.name

#  0  ->  Func('0', [])
# S(x)  ->  Func('S', [x])
# x + y  ->  Func('+', [x, y])
class Func:
    """
    Нуль, наступник або додавання.
    Приклади:
        0      -> Func('0', [])
        S(x)   -> Func('S', [x])
        x + y  -> Func('+', [x, y])
    """
    def __init__(self, name, args):
        self.name = name
        self.args = args

    def __eq__(self, other):
        return (isinstance(other, Func) and
                self.name == other.name and
                self.args == other.args)
# a = b
class Eq:
    """
    Рівність: left = right.
    Приклад: x = x  ->  Eq(Var('x'), Var('x'))
    """
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def __eq__(self, other):
        return isinstance(other, Eq) and\
                self.left == other.left and\
                self.right == other.right

# A -> B
class Implies:
    """
    Імплікація: left -> right («якщо left, то right»).
    Приклад: A -> B  ->  Implies(A, B)
    """
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def __eq__(self, other):
        return isinstance(other, Implies) and self.left == other.left and self.right == other.right


# ~A
class Not:
    """
    Заперечення: ~arg. Приклад: ~A -> Not(A)
    """
    def __init__(self, arg):
        self.arg = arg

    def __eq__(self, other):
        return isinstance(other, Not) and self.arg == other.arg


# A & B
class And:
    """
    Кон'юнкція: left & right. Приклад: A & B -> And(A, B)
    """
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def __eq__(self, other):
        return (isinstance(other, And)
                and self.left == other.left
                and self.right == other.right)


# forall x. A
class ForAll:
    """
    Квантор «для всіх»: forall var. body.
    Приклад: forall x. x = x  ->  ForAll('x', Eq(Var('x'), Var('x')))
    """
    def __init__(self, var, body):
        self.var = var
        self.body = body

    def __eq__(self, other):
        return isinstance(other, ForAll) and self.var == other.var and self.body == other.body



# ∃x. A
class Exists:
    """
    Квантор існування: exists var. body.
    Приклад: exists x. x = 0 -> Exists('x', Eq(Var('x'), Func('0', [])))
    """
    def __init__(self, var, body):
        self.var = var
        self.body = body

    def __eq__(self, other):
        return (isinstance(other, Exists)
                and self.var == other.var
                and self.body == other.body)

# 3. 2 + 0 = 2   by inst A1 [x:=2]
#    num=3, formula=..., rule='inst', refs=['A1'], subst={'x': ...}
class Step:
    """
    Один рядок доведення.
    Приклад: 3. 2 + 0 = 2  by inst A1 [x:=2]
        num     — номер кроку (3)
        formula — формула кроку (2 + 0 = 2)
        rule    — назва правила ('inst')
        refs    — посилання: кроки числами, аксіоми рядками (['A1'])
        subst   — підстановка, тільки для inst ({'x': 2})
    """
    def __init__(self, num, formula, rule, refs, subst=None):
        self.num = num
        self.formula = formula
        self.rule = rule
        self.refs = refs
        self.subst = subst
if __name__ == '__main__':
    zero = Func('0', [])
    x = Var('x')
    a = Implies(Eq(x, x), Eq(zero, zero))
    b = Implies(Eq(Var('x'), Var('x')), Eq(Func('0', []), Func('0', [])))
    print(a == b)                    # True
    print(Eq(x, zero) == Eq(zero, x))  # False
    print(Step(1, a, 'mp', [1, 2]).refs)  # [1, 2]

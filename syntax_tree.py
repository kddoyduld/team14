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



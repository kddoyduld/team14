"""Parser"""
from syntax_tree import Not, And, Implies, Var
from lexer import tokenize

class Parser:
    """Парсер, перетворює """
    def __init__(self, source):
        self.tokens = tokenize(source)
        self.pos = 0

    def peek(self):
        """look, don't move"""
        return self.tokens[self.pos]

    def advance(self):
        """take the token and move on"""
        token = self.peek()
        self.pos += 1
        return token

    def accept(self, text):
        """take it only if it matches"""
        if self.peek().text == text:
            self.advance()
            return True
        return False

    def error(self, message):
        """error message"""
        t = self.peek()
        raise ValueError(f"SyntaxError at {t.line}:{t.col}: {message}")


    def parse_implies(self):
        """parse implication"""
        left = self.parse_and()
        if self.accept("->"):
            return Implies(left, self.parse_implies())
        return left

    def parse_and(self):
        """parse and"""
        node = self.parse_not()
        while self.accept("&"):
            node = And(node, self.parse_not())
        return node

    def parse_not(self):
        """parse not"""
        if self.accept("~"):
            return Not(self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        """parse atom"""
        if self.accept("("):
            node = self.parse_implies()
            if not self.accept(")"):
                self.error("expected ')'")
            return node
        if self.peek().text[0].isalpha() and self.peek().text != "EOF":
            return Var(self.advance().text)
        self.error("expected a formula")
def parse(source):
    """parse the given formula"""
    parser = Parser(source)
    result = parser.parse_implies()
    if parser.peek().text != "EOF":
        parser.error("unexpected " + parser.peek().text)
    return result

"""Parser: formulas, terms and the whole proof file."""
import re

from logic.syntax_tree import Var, Func, Eq, Implies, Not, And, ForAll, Ex, Step
from logic.lexer import tokenize
from logic.signature import Signature, SignatureError, parse_symbol_list

KEYWORDS = ("forall", "exists")


def numeral(n):
    """2 -> S(S(0))"""
    term = Func("0", [])
    for _ in range(n):
        term = Func("S", [term])
    return term


def is_name(token):
    """identifier token (not EOF, not a numeral)"""
    return token.text[0].isalpha() and token.text != "EOF"


class Parser:
    """Перетворює текст формули або терма на AST."""

    def __init__(self, source, funcs=None):
        self.tokens = tokenize(source)
        self.pos = 0
        self.funcs = funcs or {}      # оголошені функції: імʼя -> арність

    def peek(self):
        """look, don't move"""
        return self.tokens[self.pos]

    def advance(self):
        """take the token and move on"""
        token = self.peek()
        if token.text != "EOF":
            self.pos += 1
        return token

    def accept(self, text):
        """take it only if it matches"""
        if self.peek().text == text:
            self.advance()
            return True
        return False

    def expect(self, text):
        """take it or fail"""
        if not self.accept(text):
            self.error(f"expected '{text}'")

    def error(self, message):
        """error message"""
        t = self.peek()
        raise ValueError(f"SyntaxError at {t.line}:{t.col}: {message}")

    # ------------------------------------------------------- formulas
    def parse_implies(self):
        """parse implication (right-associative)"""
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
        """parse not and quantifiers"""
        if self.accept("~"):
            return Not(self.parse_not())
        if self.peek().text in KEYWORDS:
            quant = ForAll if self.advance().text == "forall" else Ex
            if not is_name(self.peek()):
                self.error("expected a variable name")
            name = self.advance().text
            self.expect(".")
            return quant(name, self.parse_implies())   # діє якомога далі вправо
        return self.parse_atom()

    def parse_atom(self):
        """parse (formula) or an equation t1 = t2"""
        if self.peek().text == "(":
            start = self.pos
            self.advance()
            try:
                node = self.parse_implies()
                self.expect(")")
                return node
            except ValueError as first:
                # можливо це терм у дужках: (2 + 2) = 4
                self.pos = start
                try:
                    return self.parse_equation()
                except ValueError:
                    raise first from None
        return self.parse_equation()

    def parse_equation(self):
        """t1 = t2"""
        left = self.parse_term()
        self.expect("=")
        return Eq(left, self.parse_term())

    # ---------------------------------------------------------- terms
    def parse_term(self):
        """parse sums: a + b + c (left-associative)"""
        node = self.parse_term_atom()
        while self.accept("+"):
            node = Func("+", [node, self.parse_term_atom()])
        return node

    def parse_term_atom(self):
        """parse numeral, S(t), constant, variable or (t)"""
        tok = self.peek()
        if tok.text == "(":
            self.advance()
            node = self.parse_term()
            self.expect(")")
            return node
        if tok.text.isdigit():
            self.advance()
            return numeral(int(tok.text))
        if is_name(tok) and tok.text not in KEYWORDS:
            name = self.advance().text
            if name in self.funcs:
                args = []
                if self.accept("("):
                    args.append(self.parse_term())
                    while self.accept(","):
                        args.append(self.parse_term())
                    self.expect(")")
                return Func(name, args)
            return Var(name)
        self.error("expected a term")


def parse(source, funcs=None):
    """parse the given formula"""
    parser = Parser(source, funcs)
    result = parser.parse_implies()
    if parser.peek().text != "EOF":
        parser.error("unexpected " + parser.peek().text)
    return result


def parse_term(source, funcs=None):
    """parse the given term"""
    parser = Parser(source, funcs)
    result = parser.parse_term()
    if parser.peek().text != "EOF":
        parser.error("unexpected " + parser.peek().text)
    return result


# ------------------------------------------------------------ file level
SECTION = re.compile(r"^(domain|functions|predicates|axioms|goal|proof)\s*:\s*(.*)$")
STEP = re.compile(r"^(\d+)\s*\.\s*(.+?)\s+by\s+(\w+)\s*(.*)$")


def split_top(text):
    """split on commas that are not inside parentheses"""
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _formula(text, funcs, preds):
    formula = parse(text, funcs)
    Signature(funcs, preds).check_formula(formula)
    return formula


def _step(line, funcs, preds):
    m = STEP.match(line)
    if not m:
        raise ValueError("expected 'N. formula by rule [refs] [substitution]'")
    num, text, rule, rest = m.groups()

    subst = None
    sm = re.search(r"\[(.*)\]", rest)
    if sm:
        subst = {}
        for pair in split_top(sm.group(1)):
            var, sep, term_text = pair.partition(":=")
            if not sep:
                raise ValueError(f"bad substitution '{pair}', expected x:=term")
            term = parse_term(term_text, funcs)
            Signature(funcs, preds).check_term(term)
            subst[var.strip()] = term
        rest = rest[:sm.start()] + rest[sm.end():]

    refs = [int(r) if r.isdigit() else r
            for r in re.split(r"[\s,]+", rest.strip()) if r]
    return Step(int(num), _formula(text, funcs, preds), rule, refs, subst)


def parse_proof_file(path):
    """parse the given file -> (axioms: {name: formula}, goal, steps: [Step])"""
    funcs, preds = {}, {}
    axioms, goal, steps = {}, None, []
    section = None

    with open(path, encoding="utf-8") as f:
        for n, raw in enumerate(f, 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            try:
                m = SECTION.match(line)
                if m:
                    section, rest = m.groups()
                    if section == "functions":
                        funcs = parse_symbol_list(rest)
                    elif section == "predicates":
                        preds = parse_symbol_list(rest)
                    elif section == "goal":
                        goal = _formula(rest, funcs, preds)
                elif section == "axioms":
                    name, colon, text = line.partition(":")
                    if not colon:
                        raise ValueError("expected 'NAME: formula'")
                    axioms[name.strip()] = _formula(text, funcs, preds)
                elif section == "proof":
                    steps.append(_step(line, funcs, preds))
                else:
                    raise ValueError("line is outside of any section")
            except (ValueError, SignatureError) as err:
                raise ValueError(f"line {n}: {err}") from None

    return axioms, goal, steps

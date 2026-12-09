from logic.rules import RULES

def check_proof(axioms, goal, steps):
    facts = {}

    for step in steps:
        rule = RULES.get(step.rule)
        if rule is None or not rule(step, facts, axioms):
            print(f"Step {step.num}: FAIL ({label(step)})")
            print(f"Proof is INVALID: step {step.num} is wrong.")
            return False

        print(f"Step {step.num}: OK ({label(step)})")
        facts[step.num] = step.formula
    if steps and steps[-1].formula == goal:
        print("Proof is VALID: goal reached.")
        return True
    print("Proof is INVALID: goal not reached.")
    return False

def label(step):
    refs = ', '.join(str(r) for r in step.refs)
    return f"{step.rule} {refs}".strip()
if __name__ == '__main__':
    from syntax_tree import Func, Eq, Implies, Step

    zero = Func('0', [])
    one = Func('S', [zero])
    A = Eq(zero, zero)
    B = Eq(one, one)
    axioms_ = {'A1': A, 'A2': Implies(A, B)}

    steps_ = [
        Step(1, A, 'axiom', ['A1']),
        Step(2, Implies(A, B), 'axiom', ['A2']),
        Step(3, B, 'mp', [1, 2]),
    ]
    check_proof(axioms_, B, steps_)

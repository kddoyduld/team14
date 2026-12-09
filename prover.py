import argparse
from logic.checker import check_proof
from logic.parse import parse_proof_file


def main():
    parser = argparse.ArgumentParser(
        description="Proof Checker",
        epilog="Приклад запуску: python prover.py examples/two_plus_two.txt",
    )
    parser.add_argument("input", help="Шлях до файлу з доведенням")
    args = parser.parse_args()

    try:
        axioms, goal, steps = parse_proof_file(args.input)
    except FileNotFoundError:
        print(f"Error: файл '{args.input}' не знайдено.")
        return
    except ValueError as err:
        print(f"Error: {err}")
        return

    if goal is None:
        print("Error: у файлі не вказано goal.")
        return

    check_proof(axioms, goal, steps)


if __name__ == "__main__":
    main()

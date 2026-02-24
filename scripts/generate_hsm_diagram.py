import argparse
import shutil
import sys

from statemachine import State
from statemachine import StateMachine


class Checkout(StateMachine):
    cart = State(
        initial=True,
        states={
            "idle": State(initial=True),
            "editing": State(),
        },
    )
    payment = State(
        states={
            "pending": State(initial=True),
            "confirmed": State(),
        },
    )
    done = State(final=True)

    edit = cart.idle.to(cart.editing)
    review = cart.editing.to(payment)
    confirm = payment.pending.to(payment.confirmed)
    complete = payment.confirmed.to(done)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate HSM diagram for Checkout example.")
    parser.add_argument(
        "--out",
        default="docs/images/readme_hsm_checkout.png",
        help="Output path for PNG.",
    )
    args = parser.parse_args(argv)

    if shutil.which("dot") is None:
        print("Graphviz 'dot' not found in PATH. Install Graphviz and retry.", file=sys.stderr)
        return 2

    sm = Checkout()
    sm._graph().write_png(args.out)
    print(f"Wrote diagram to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

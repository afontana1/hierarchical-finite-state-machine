import argparse
import shutil
import sys
from pathlib import Path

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


class DocumentFlow(StateMachine):
    draft = State(
        initial=True,
        states={
            "editing": State(initial=True),
            "review": State(),
        },
    )
    published = State(final=True)

    submit = draft.editing.to(draft.review)
    approve = draft.review.to(published)
    reopen = draft.review.to(draft.editing)


class OrderFulfillment(StateMachine):
    order = State(
        initial=True,
        states={
            "new": State(initial=True),
            "packed": State(),
            "shipped": State(),
        },
    )
    returns = State(
        states={
            "requested": State(initial=True),
            "received": State(),
        },
    )
    closed = State(final=True)

    pack = order.new.to(order.packed)
    ship = order.packed.to(order.shipped)
    request_return = order.shipped.to(returns)
    receive_return = returns.requested.to(returns.received)
    close = returns.received.to(closed)


EXAMPLES = {
    "checkout": Checkout,
    "document_flow": DocumentFlow,
    "order_fulfillment": OrderFulfillment,
}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate HSM example diagrams.")
    parser.add_argument(
        "--out-dir",
        default="docs/images",
        help="Output directory for PNGs.",
    )
    args = parser.parse_args(argv)

    if shutil.which("dot") is None:
        print("Graphviz 'dot' not found in PATH. Install Graphviz and retry.", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for key, sm_cls in EXAMPLES.items():
        sm = sm_cls()
        out_path = out_dir / f"readme_hsm_{key}.png"
        sm._graph().write_png(str(out_path))
        print(f"Wrote {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Hierarchical State Machines (HSM)

This page focuses on defining and using hierarchical state machines (HSM). A composite state
contains nested child states and the machine always runs in a leaf state.

## Setup

```py
>>> from statemachine import StateMachine, State

>>> class Checkout(StateMachine):
...     cart = State(initial=True, states={
...         "idle": State(initial=True),
...         "editing": State(),
...     })
...     payment = State(states={
...         "pending": State(initial=True),
...         "confirmed": State(),
...     })
...     done = State(final=True)
...
...     edit = cart.idle.to(cart.editing)
...     review = cart.editing.to(payment)  # target composite -> enters payment.pending
...     confirm = payment.pending.to(payment.confirmed)
...     complete = payment.confirmed.to(done)
```

## Usage

```py
>>> sm = Checkout()
>>> sm.current_state.path
'cart.idle'

>>> sm.edit()
>>> sm.current_state.path
'cart.editing'

>>> sm.review()
>>> sm.current_state.path
'payment.pending'

>>> sm.confirm()
>>> sm.complete()
>>> sm.current_state.path
'done'
```

## Rendering a hierarchical diagram (PNG)

```py
>>> # This example will only run on automated tests if dot is present
>>> getfixture("requires_dot_installed")
>>> img_path = "docs/images/readme_hsm_checkout.png"
>>> sm = Checkout()
>>> sm._graph().write_png(img_path)
```

## More examples and diagrams

Generate multiple HSM diagrams at once:

```bash
python scripts/generate_hsm_examples.py
```

This creates:

- `docs/images/readme_hsm_checkout.png`
- `docs/images/readme_hsm_document_flow.png`
- `docs/images/readme_hsm_order_fulfillment.png`

## Behavior summary

- The current state is stored as a dotted path like `payment.pending`.
- Events are resolved from the active leaf state up through its ancestors.
- Targeting a composite state automatically enters its initial child.
- Entry/exit callbacks run for every state crossed between source and target.

## Path-based callbacks

Path-aware callbacks disambiguate duplicate child IDs. Dots are replaced with double underscores:

```py
def on_enter_payment__pending(self):
    ...
```

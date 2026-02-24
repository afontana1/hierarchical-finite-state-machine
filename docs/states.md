
# States

{ref}`State`, as the name says, holds the representation of a state in a {ref}`StateMachine`.

```{eval-rst}
.. autoclass:: statemachine.state.State
    :noindex:
```

```{seealso}
How to define and attach [](actions.md) to {ref}`States`.
```


## Initial state

A {ref}`StateMachine` should have one and only one `initial` {ref}`state`.


The initial {ref}`state` is entered when the machine starts and the corresponding entering
state {ref}`actions` are called if defined.

## Hierarchical states (HSM)

You can define nested (composite) states by passing `states=` to a `State`. Each composite state
must declare exactly one initial child. The machine always runs in a **leaf state**, but events
defined on any ancestor are available at runtime.

```py
>>> from statemachine import StateMachine, State

>>> class DocumentFlow(StateMachine):
...     draft = State(initial=True, states={
...         "editing": State(initial=True),
...         "review": State(),
...     })
...     published = State(final=True)
...
...     submit = draft.editing.to(draft.review)
...     approve = draft.review.to(published)
...     reopen = draft.review.to(draft.editing)

>>> sm = DocumentFlow()
>>> sm.current_state.path
'draft.editing'
```

### Full example: setup + usage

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

### Rendering a hierarchical diagram (PNG)

```py
>>> # This example will only run on automated tests if dot is present
>>> getfixture("requires_dot_installed")
>>> img_path = "docs/images/readme_hsm_checkout.png"
>>> sm = Checkout()
>>> sm._graph().write_png(img_path)
```

### State paths and storage

The current state is stored as a dotted path like `draft.review` in the model field. This keeps
state identity unambiguous even if child IDs repeat under different parents.

### Callback naming with paths

Path-aware callbacks are supported to disambiguate duplicate child IDs. Dots are replaced with
double underscores:

```py
def on_enter_draft__review(self):
    ...
```

### Transition resolution and entry/exit behavior

- Events are searched from the leaf state up through its ancestors.
- When a transition crosses the hierarchy, entry/exit callbacks run for each state between the
  source and target (computed via lowest common ancestor).
- Targeting a composite state automatically enters its initial child.

## State Transitions

All states should have at least one transition to and from another state.

If any states are unreachable from the initial state, an `InvalidDefinition` exception will be thrown.

```py
>>> from statemachine import StateMachine, State

>>> class TrafficLightMachine(StateMachine):
...     "A workflow machine"
...     red = State('Red', initial=True, value=1)
...     green = State('Green', value=2)
...     orange = State('Orange', value=3)
...     hazard = State('Hazard', value=4)
...
...     cycle = red.to(green) | green.to(orange) | orange.to(red)
...     blink = hazard.to.itself()
Traceback (most recent call last):
...
InvalidDefinition: There are unreachable states. The statemachine graph should have a single component. Disconnected states: ['hazard']
```

`StateMachine` will also check that all non-final states have an outgoing transition, and warn you if any states would result in
the statemachine becoming trapped in a non-final state with no further transitions possible.

```{note}
This will currently issue a warning, but can be turned into an exception by setting `strict_states=True` on the class.
```

```py
>>> from statemachine import StateMachine, State

>>> class TrafficLightMachine(StateMachine, strict_states=True):
...     "A workflow machine"
...     red = State('Red', initial=True, value=1)
...     green = State('Green', value=2)
...     orange = State('Orange', value=3)
...     hazard = State('Hazard', value=4)
...
...     cycle = red.to(green) | green.to(orange) | orange.to(red)
...     fault = red.to(hazard) | green.to(hazard) | orange.to(hazard)
Traceback (most recent call last):
...
InvalidDefinition: All non-final states should have at least one outgoing transition. These states have no outgoing transition: ['hazard']
```

```{warning}
`strict_states=True` will become the default behaviour in future versions.
```


(final-state)=
## Final state


You can explicitly set final states.
Transitions from these states are not allowed and will raise exceptions.

```py
>>> from statemachine import StateMachine, State

>>> class CampaignMachine(StateMachine):
...     "A workflow machine"
...     draft = State('Draft', initial=True, value=1)
...     producing = State('Being produced', value=2)
...     closed = State('Closed', final=True, value=3)
...
...     add_job = draft.to.itself() | producing.to.itself() | closed.to(producing)
...     produce = draft.to(producing)
...     deliver = producing.to(closed)
Traceback (most recent call last):
...
InvalidDefinition: Cannot declare transitions from final state. Invalid state(s): ['closed']

```

If you mark any states as final, `StateMachine` will check that all non-final states have a path to reach at least one final state.

```{note}
This will currently issue a warning, but can be turned into an exception by setting `strict_states=True` on the class.
```

```py
>>> class CampaignMachine(StateMachine, strict_states=True):
...     "A workflow machine"
...     draft = State('Draft', initial=True, value=1)
...     producing = State('Being produced', value=2)
...     abandoned = State('Abandoned', value=3)
...     closed = State('Closed', final=True, value=4)
...
...     add_job = draft.to.itself() | producing.to.itself()
...     produce = draft.to(producing)
...     abandon = producing.to(abandoned) | abandoned.to(abandoned)
...     deliver = producing.to(closed)
Traceback (most recent call last):
...
InvalidDefinition: All non-final states should have at least one path to a final state. These states have no path to a final state: ['abandoned']

```

```{warning}
`strict_states=True` will become the default behaviour in future versions.
```

You can query a list of all final states from your statemachine.

```py
>>> class CampaignMachine(StateMachine):
...     "A workflow machine"
...     draft = State('Draft', initial=True, value=1)
...     producing = State('Being produced', value=2)
...     closed = State('Closed', final=True, value=3)
...
...     add_job = draft.to.itself() | producing.to.itself()
...     produce = draft.to(producing)
...     deliver = producing.to(closed)

>>> machine = CampaignMachine()

>>> machine.final_states
[State('Closed', id='closed', value=3, initial=False, final=True)]

>>> machine.current_state in machine.final_states
False

```

## States from Enum types

{ref}`States` can also be declared from standard `Enum` classes.

For this, use {ref}`States (class)` to convert your `Enum` type to a list of {ref}`State` objects.


```{eval-rst}
.. automethod:: statemachine.states.States.from_enum
  :noindex:
```

```{seealso}
See the example {ref}`sphx_glr_auto_examples_enum_campaign_machine.py`.
```

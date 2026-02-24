# Python Hierarchical State Machine

This is an extension of [python-statemachine](https://github.com/fgmacedo/python-statemachine), an intuitive and powerful state machine library designed for a great developer experience. I have extended the pythonic and expressive API for implementing state
machines in sync or asynchronous Python codebases, making hierarchical state machines (HSM) easier to implement.

## Features

- **Basic components**: Define **States**, **Events**, and **Transitions** to model your logic.
- **Hierarchical states (HSM)**: Compose states into parents and children, with leaf-state execution and ancestor transitions.
- **Actions and handlers**: Attach actions and handlers to states, events, and transitions.
- **Conditional transitions**: Implement **Guards** and **Validators** to control transitions.
- **Full async support**: Await events and dispatch callbacks asynchronously.
- **Full sync support**: Use the same state machine from synchronous codebases.
- **Declarative and simple API**: Clean, readable class definitions.
- **Observer pattern support**: Register external objects to listen to callbacks.
- **Decoupled design**: Separate the state machine from the model.
- **Correctness guarantees**:
   - Exactly one `initial` root state.
   - Each composite state has exactly one initial child.
   - No transitions from `final` states.
   - All non-final leaf states have at least one path to a final state if final states are declared.
   - The state graph is a single component.
- **Flexible event dispatching**: Pass extra data to all callbacks.
- **Dependency injection**: Parameters are injected based on callback signatures.
- **Graphical representation**: Generate diagrams, including composite state clusters.
- **Internationalization support**: Error messages in multiple languages.
- **Domain model integration**: Mixins for domain objects.
- **Django integration**: Auto-discover state machines in Django apps.



## Installing

To install Python State Machine, run this command in your terminal:

    pip install python-statemachine

To generate diagrams from your machines, you'll also need `pydot` and `Graphviz`. You can
install this library already with `pydot` dependency using the `extras` install option. See
our docs for more details.

    pip install python-statemachine[diagrams]

## First example

Define your state machine:

```py
>>> from statemachine import StateMachine, State

>>> class TrafficLightMachine(StateMachine):
...     "A traffic light machine"
...     green = State(initial=True)
...     yellow = State()
...     red = State()
...
...     cycle = (
...         green.to(yellow)
...         | yellow.to(red)
...         | red.to(green)
...     )
...
...     def before_cycle(self, event: str, source: State, target: State, message: str = ""):
...         message = ". " + message if message else ""
...         return f"Running {event} from {source.id} to {target.id}{message}"
...
...     def on_enter_red(self):
...         print("Don't move.")
...
...     def on_exit_red(self):
...         print("Go ahead!")

```

You can now create an instance:

```py
>>> sm = TrafficLightMachine()

```

This state machine can be represented graphically as follows:

```py
>>> # This example will only run on automated tests if dot is present
>>> getfixture("requires_dot_installed")
>>> img_path = "docs/images/readme_trafficlightmachine.png"
>>> sm._graph().write_png(img_path)

```

Where on the `TrafficLightMachine`, we've defined `green`, `yellow`, and `red` as states, and
one event called `cycle`, which is bound to the transitions from `green` to `yellow`, `yellow` to `red`,
and `red` to `green`. We also have defined three callbacks by name convention, `before_cycle`, `on_enter_red`, and `on_exit_red`.


Then start sending events to your new state machine:

```py
>>> sm.send("cycle")
'Running cycle from green to yellow'

```

**That's it.** This is all an external object needs to know about your state machine: How to send events.
Ideally, all states, transitions, and actions should be kept internally and not checked externally to avoid unnecessary coupling.

But if your use case needs, you can inspect state machine properties, like the current state:

```py
>>> sm.current_state.id
'yellow'

```

Or get a complete state representation for debugging purposes:

```py
>>> sm.current_state
State('Yellow', id='yellow', value='yellow', initial=False, final=False)

```

The `State` instance can also be checked by equality:

```py
>>> sm.current_state == TrafficLightMachine.yellow
True

>>> sm.current_state == sm.yellow
True

```

Or you can check if a state is active at any time:

```py
>>> sm.green.is_active
False

>>> sm.yellow.is_active
True

>>> sm.red.is_active
False

```

Easily iterate over all states:

```py
>>> [s.id for s in sm.states]
['green', 'yellow', 'red']

```

Or over events:

```py
>>> [t.id for t in sm.events]
['cycle']

```

Call an event by its id:

```py
>>> sm.cycle()
Don't move.
'Running cycle from yellow to red'

```
Or send an event with the event id:

```py
>>> sm.send('cycle')
Go ahead!
'Running cycle from red to green'

>>> sm.green.is_active
True

```

You can pass arbitrary positional or keyword arguments to the event, and
they will be propagated to all actions and callbacks using something similar to dependency injection. In other words, the library will only inject the parameters declared on the
callback method.

Note how `before_cycle` was declared:

```py
def before_cycle(self, event: str, source: State, target: State, message: str = ""):
    message = ". " + message if message else ""
    return f"Running {event} from {source.id} to {target.id}{message}"
```

The params `event`, `source`, `target` (and others) are available built-in to be used on any action.
The param `message` is user-defined, in our example we made it default empty so we can call `cycle` with
or without a `message` parameter.

If we pass a `message` parameter, it will be used on the `before_cycle` action:

```py
>>> sm.send("cycle", message="Please, now slowdown.")
'Running cycle from green to yellow. Please, now slowdown.'

```


By default, events with transitions that cannot run from the current state or unknown events
raise a `TransitionNotAllowed` exception:

```py
>>> sm.send("go")
Traceback (most recent call last):
statemachine.exceptions.TransitionNotAllowed: Can't go when in Yellow.

```

Keeping the same state as expected:

```py
>>> sm.yellow.is_active
True

```

A human-readable name is automatically derived from the `State.id`, which is used on the messages
and in diagrams:

```py
>>> sm.current_state.name
'Yellow'

```

## Hierarchical state machines (HSM)

You can define nested (composite) states by passing `states=` to a `State`. Each composite state
must declare exactly one initial child. The machine always runs in a **leaf state**, but events
defined on any ancestor are available at runtime (ancestor override).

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

>>> sm.submit()
>>> sm.current_state.path
'draft.review'

>>> sm.approve()
>>> sm.current_state.path
'published'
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

### More hierarchical examples (with diagrams)

Run this script after installing Graphviz to generate multiple HSM diagrams:

```bash
python scripts/generate_hsm_examples.py
```

Generated images:

- `docs/images/readme_hsm_checkout.png`
- `docs/images/readme_hsm_document_flow.png`
- `docs/images/readme_hsm_order_fulfillment.png`

![](docs/images/readme_hsm_checkout.png)
![](docs/images/readme_hsm_document_flow.png)
![](docs/images/readme_hsm_order_fulfillment.png)

### State paths and storage

- The machine stores the current state as a **dotted path** like `draft.review`.
- The path is saved in the model field (`state_field`) so it is unambiguous even if child IDs repeat
  under different parents.
- `current_state` returns the active **leaf** state; use `current_state.path` to inspect full context.

### Callback naming with paths

Path-aware callbacks are supported to disambiguate duplicate child IDs. Dots are replaced with
double underscores:

```py
def on_enter_draft__review(self):
    ...

def on_exit_draft__review(self):
    ...
```

### Transition resolution and entry/exit behavior

- Events are searched from the leaf state up through its ancestors.
- When a transition crosses the hierarchy, entry/exit callbacks run for each state between the
  source and target (computed via lowest common ancestor).
- Targeting a composite state automatically enters its initial child.

## Async support

We support native coroutine using `asyncio`, enabling seamless integration with asynchronous code.
There's no change on the public API of the library to work on async codebases.


```py
>>> class AsyncStateMachine(StateMachine):
...     initial = State('Initial', initial=True)
...     final = State('Final', final=True)
...
...     advance = initial.to(final)
...
...     async def on_advance(self):
...         return 42

>>> async def run_sm():
...     sm = AsyncStateMachine()
...     result = await sm.advance()
...     print(f"Result is {result}")
...     print(sm.current_state)

>>> asyncio.run(run_sm())
Result is 42
Final

```

## A more useful example

A simple didactic state machine for controlling an `Order`:

```py
>>> class OrderControl(StateMachine):
...     waiting_for_payment = State(initial=True)
...     processing = State()
...     shipping = State()
...     completed = State(final=True)
...
...     add_to_order = waiting_for_payment.to(waiting_for_payment)
...     receive_payment = (
...         waiting_for_payment.to(processing, cond="payments_enough")
...         | waiting_for_payment.to(waiting_for_payment, unless="payments_enough")
...     )
...     process_order = processing.to(shipping, cond="payment_received")
...     ship_order = shipping.to(completed)
...
...     def __init__(self):
...         self.order_total = 0
...         self.payments = []
...         self.payment_received = False
...         super(OrderControl, self).__init__()
...
...     def payments_enough(self, amount):
...         return sum(self.payments) + amount >= self.order_total
...
...     def before_add_to_order(self, amount):
...         self.order_total += amount
...         return self.order_total
...
...     def before_receive_payment(self, amount):
...         self.payments.append(amount)
...         return self.payments
...
...     def after_receive_payment(self):
...         self.payment_received = True
...
...     def on_enter_waiting_for_payment(self):
...         self.payment_received = False

```

You can use this machine as follows.

```py
>>> control = OrderControl()

>>> control.add_to_order(3)
3

>>> control.add_to_order(7)
10

>>> control.receive_payment(4)
[4]

>>> control.current_state.id
'waiting_for_payment'

>>> control.current_state.name
'Waiting for payment'

>>> control.process_order()
Traceback (most recent call last):
...
statemachine.exceptions.TransitionNotAllowed: Can't process_order when in Waiting for payment.

>>> control.receive_payment(6)
[4, 6]

>>> control.current_state.id
'processing'

>>> control.process_order()

>>> control.ship_order()

>>> control.payment_received
True

>>> control.order_total
10

>>> control.payments
[4, 6]

>>> control.completed.is_active
True

```
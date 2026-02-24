# HSM Extensions to the Codebase

This document summarizes the extensions and behavioral changes added to support hierarchical
state machines (HSM).

## Core model changes

- **Composite states**: `State` can now accept `states=` to define nested child states.
- **Parent/child links**: each state keeps `parent` and `children` references.
- **State path**: each state has a `path` (e.g. `cart.editing`) derived from its ancestry.
- **Leaf execution**: the machine always executes in a leaf state even when transitioning to a
  composite state.

## Storage model

- `current_state_value` stores the **dotted path** rather than the raw enum/value.
- This guarantees uniqueness when child IDs repeat under different parents.

## Transition resolution

- Events are resolved from the active leaf state and then walked **up the ancestor chain**.
- The first matching transition whose guards pass is executed.

## Entry/exit semantics

- Transitions compute a **lowest common ancestor (LCA)** between source and target.
- **Exit callbacks** are invoked from the source leaf up to (but not including) the LCA.
- **Enter callbacks** are invoked from the LCA down to the target leaf.
- Transitions targeting a composite state **deep‑enter** the composite’s initial child.

## Callback conventions

- Existing callbacks still work (e.g. `on_enter_<state_id>`).
- Added **path‑aware callbacks** using `.` → `__` conversion:
  - `on_enter_cart__editing`
  - `on_exit_payment__pending`

## Validation changes

- Exactly **one root initial** state is required.
- Every **composite state** must have exactly one **initial child**.
- Graph validation and reachability checks operate on **leaf states**.

## Diagrams

- Diagram generation now renders **composite states as clusters** (subgraphs).
- Node IDs use `state.path` to prevent collisions.

## Public API additions

- `State.path`, `State.parent`, `State.children`, `State.is_composite`, `State.is_leaf`.
- `State.ancestors()` and `State.descendants()` helpers.
- `StateMachine.allowed_events` now includes events from ancestors.

## Test and tooling adjustments

- New HSM tests covering:
  - initial leaf activation
  - ancestor transition resolution
  - deep‑enter of composites
  - path‑based callbacks
- Diagram generation scripts for HSM examples:
  - `scripts/generate_hsm_diagram.py`
  - `scripts/generate_hsm_examples.py`

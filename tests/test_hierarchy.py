import pytest

from statemachine import State
from statemachine import StateMachine


class HsmMachine(StateMachine):
    root = State(initial=True, states={
        "idle": State(initial=True),
        "busy": State(),
    })
    child = State(states={
        "idle": State(initial=True),
        "busy": State(),
    })

    # Transitions defined on composite states
    start = root.to(root.busy)
    stop = root.busy.to(root.idle)
    handoff = root.busy.to(child.idle)
    work = child.idle.to(child.busy)
    back = child.busy.to(root.idle)

    def on_enter_root__busy(self):
        self._entered = getattr(self, "_entered", []) + ["root.busy"]

    def on_enter_child__idle(self):
        self._entered = getattr(self, "_entered", []) + ["child.idle"]

    def on_exit_root__busy(self):
        self._exited = getattr(self, "_exited", []) + ["root.busy"]


def test_initial_state_resolves_to_leaf():
    sm = HsmMachine()
    assert sm.current_state.path == "root.idle"


def test_ancestor_override_transition_resolution():
    sm = HsmMachine()
    sm.start()
    assert sm.current_state.path == "root.busy"
    sm.stop()
    assert sm.current_state.path == "root.idle"


def test_composite_target_deep_enters_initial_child():
    sm = HsmMachine()
    sm.start()
    sm.handoff()
    assert sm.current_state.path == "child.idle"


def test_path_based_enter_exit_callbacks():
    sm = HsmMachine()
    sm.start()
    sm.handoff()
    sm.work()
    sm.back()
    assert "root.busy" in getattr(sm, "_entered", [])
    assert "child.idle" in getattr(sm, "_entered", [])
    assert "root.busy" in getattr(sm, "_exited", [])

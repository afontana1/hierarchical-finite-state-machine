from collections import deque
from threading import Lock
from typing import TYPE_CHECKING
from weakref import proxy

from ..event import BoundEvent
from ..event_data import TriggerData
from ..exceptions import InvalidDefinition
from ..state import State
from ..transition import Transition

if TYPE_CHECKING:
    from ..statemachine import StateMachine


class BaseEngine:
    def __init__(self, sm: "StateMachine", rtc: bool = True):
        self.sm: StateMachine = proxy(sm)
        self._external_queue: deque = deque()
        self._sentinel = object()
        self._rtc = rtc
        self._processing = Lock()

    def put(self, trigger_data: TriggerData):
        """Put the trigger on the queue without blocking the caller."""
        self._external_queue.append(trigger_data)

    def start(self):
        if self.sm.current_state_value is not None:
            return

        trigger_data = TriggerData(
            machine=self.sm,
            event=BoundEvent("__initial__", _sm=self.sm),
        )
        self.put(trigger_data)

    def _initial_transition(self, trigger_data):
        transition = Transition(State(), self.sm._get_initial_state(), event="__initial__")
        transition._specs.clear()
        return transition

    def _resolve_target_leaf(self, target: State) -> State:
        current = target
        while getattr(current, "is_composite", False):
            initials = [s for s in current.children if s.initial]
            if len(initials) != 1:
                raise InvalidDefinition(
                    f"Composite state '{current.path}' has no initial child."
                )
            current = initials[0]
        return current

    def _path_to_root(self, state: State):
        path = []
        current = state
        while current is not None:
            path.append(current)
            current = current.parent
        return path

    def _path_from_root(self, state: State):
        return list(reversed(self._path_to_root(state)))

    def _exit_enter_states(self, source: State, target: State):
        if source == target:
            return [source], [target]

        source_line = self._path_from_root(source)
        target_line = self._path_from_root(target)

        i = 0
        max_len = min(len(source_line), len(target_line))
        while i < max_len and source_line[i] == target_line[i]:
            i += 1

        lca = source_line[i - 1] if i > 0 else None

        exit_states = self._path_to_root(source)
        if lca is not None and lca in exit_states:
            exit_states = exit_states[: exit_states.index(lca)]

        enter_states = target_line[i:]
        return exit_states, enter_states

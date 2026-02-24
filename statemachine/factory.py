import warnings
from collections import deque
from typing import TYPE_CHECKING
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

from . import registry
from .event import Event
from .exceptions import InvalidDefinition
from .graph import iterate_states_and_transitions
from .i18n import _
from .state import State
from .states import States
from .transition import Transition
from .transition_list import TransitionList


class StateMachineMetaclass(type):
    "Metaclass for constructing StateMachine classes"

    def __init__(
        cls,
        name: str,
        bases: Tuple[type],
        attrs: Dict[str, Any],
        strict_states: bool = False,
    ) -> None:
        super().__init__(name, bases, attrs)
        registry.register(cls)
        cls.name = cls.__name__
        cls.root_states: States = States()
        cls.states: List[State] = []
        cls.states_map: Dict[str, State] = {}
        """Map of ``state.path`` to the corresponding :ref:`state`."""
        cls.values_map: Dict[Any, List[State]] = {}
        
        cls._abstract = True
        cls._strict_states = strict_states
        cls._events: Dict[Event, None] = {}  # used Dict to preserve order and avoid duplicates
        cls._protected_attrs: set = set()
        cls._events_to_update: Dict[Event, Event | None] = {}
        cls._states_set: set = set()

        cls.add_inherited(bases)
        cls.add_from_attributes(attrs)
        cls._update_event_references()

        try:
            cls.initial_state: State = next(s for s in cls.root_states if s.initial)
        except StopIteration:
            cls.initial_state = None  # Abstract SM still don't have states

        cls.final_states: List[State] = [state for state in cls.states if state.final]

        cls._check()
        cls._setup()

    if TYPE_CHECKING:
        """Makes mypy happy with dynamic created attributes"""

        def __getattr__(self, attribute: str) -> Any: ...

    def _check(cls):
        has_states = bool(cls.states)
        has_events = bool(cls._events)

        cls._abstract = not has_states and not has_events

        # do not validate the base abstract classes
        if cls._abstract:
            return

        if not has_states:
            raise InvalidDefinition(_("There are no states."))

        if not has_events:
            raise InvalidDefinition(_("There are no events."))

        cls._check_initial_state()
        cls._check_final_states()
        cls._check_disconnected_state()
        cls._check_trap_states()
        cls._check_reachable_final_states()

    def _check_initial_state(cls):
        initials = [s for s in cls.root_states if s.initial]
        if len(initials) != 1:
            raise InvalidDefinition(
                _(
                    "There should be one and only one initial state. "
                    "You currently have these: {!r}"
                ).format([s.id for s in initials])
            )

        cls._check_composite_initial_states()

    def _check_composite_initial_states(cls):
        for state in cls.states:
            if not state.is_composite:
                continue
            initials = [s for s in state.children if s.initial]
            if len(initials) != 1:
                raise InvalidDefinition(
                    _(
                        "Composite state '{}' should have one and only one initial child. "
                        "You currently have these: {!r}"
                    ).format(state.path, [s.id for s in initials])
                )

    def _check_final_states(cls):
        final_state_with_invalid_transitions = [
            state for state in cls.final_states if state.transitions
        ]

        if final_state_with_invalid_transitions:
            raise InvalidDefinition(
                _("Cannot declare transitions from final state. Invalid state(s): {}").format(
                    [s.id for s in final_state_with_invalid_transitions]
                )
            )

    def _check_trap_states(cls):
        trap_states = [
            s for s in cls._leaf_states() if not s.final and not cls._has_available_transitions(s)
        ]
        if trap_states:
            message = _(
                "All non-final states should have at least one outgoing transition. "
                "These states have no outgoing transition: {!r}"
            ).format([s.id for s in trap_states])
            if cls._strict_states:
                raise InvalidDefinition(message)
            else:
                warnings.warn(message, UserWarning, stacklevel=4)

    def _check_reachable_final_states(cls):
        if not any(s.final for s in cls.states):
            return  # No need to check final reachability
        disconnected_states = cls._states_without_path_to_final_states()
        if disconnected_states:
            message = _(
                "All non-final states should have at least one path to a final state. "
                "These states have no path to a final state: {!r}"
            ).format([s.id for s in disconnected_states])
            if cls._strict_states:
                raise InvalidDefinition(message)
            else:
                warnings.warn(message, UserWarning, stacklevel=1)

    def _states_without_path_to_final_states(cls):
        leaf_states = cls._leaf_states()
        if not leaf_states:
            return []

        graph = cls._build_leaf_graph()
        final_leafs = {s for s in leaf_states if s.final}

        def can_reach_final(start):
            visit = deque([start])
            seen = set()
            while visit:
                node = visit.popleft()
                if node in seen:
                    continue
                seen.add(node)
                if node in final_leafs:
                    return True
                visit.extend(graph.get(node, []))
            return False

        return [s for s in leaf_states if not s.final and not can_reach_final(s)]

    def _disconnected_states(cls, starting_state):
        graph = cls._build_leaf_graph()
        visit = deque([starting_state])
        seen = set()
        while visit:
            node = visit.popleft()
            if node in seen:
                continue
            seen.add(node)
            visit.extend(graph.get(node, []))
        return set(cls._leaf_states()) - seen

    def _check_disconnected_state(cls):
        if cls.initial_state is None:
            return
        initial_leaf = cls._resolve_initial_leaf(cls.initial_state)
        disconnected_states = cls._disconnected_states(initial_leaf)
        if disconnected_states:
            raise InvalidDefinition(
                _(
                    "There are unreachable states. "
                    "The statemachine graph should have a single component. "
                    "Disconnected states: {}"
                ).format([s.id for s in disconnected_states])
            )

    def _setup(cls):
        for visited in iterate_states_and_transitions(cls.states):
            visited._setup()

        cls._protected_attrs = {
            "_abstract",
            "model",
            "state_field",
            "start_value",
            "initial_state",
            "final_states",
            "states",
            "root_states",
            "_events",
            "states_map",
            "send",
        } | {s.id for s in cls.states}

    def add_inherited(cls, bases):
        for base in bases:
            for state in getattr(base, "root_states", []):
                cls.add_state(state.id, state, parent=None)

            events = getattr(base, "_events", {})
            for event in events:
                cls.add_event(event=Event(id=event.id, name=event.name))

    def add_from_attributes(cls, attrs):  # noqa: C901
        for key, value in attrs.items():
            if isinstance(value, States):
                cls._add_states_from_dict(value)
            if isinstance(value, State):
                cls.add_state(key, value)
            elif isinstance(value, (Transition, TransitionList)):
                cls.add_event(event=Event(transitions=value, id=key, name=key))
            elif isinstance(value, (Event,)):
                cls.add_event(
                    event=Event(
                        transitions=value._transitions,
                        id=key,
                        name=value.name,
                    ),
                    old_event=value,
                )
            elif getattr(value, "attr_name", None):
                cls._add_unbounded_callback(key, value)

    def _add_states_from_dict(cls, states):
        for state_id, state in states.items():
            cls.add_state(state_id, state, parent=None)

    def _add_unbounded_callback(cls, attr_name, func):
        # if func is an event, the `attr_name` will be replaced by an event trigger,
        # so we'll also give the ``func`` a new unique name to be used by the callback
        # machinery that is stored at ``func.attr_name``
        setattr(cls, func.attr_name, func)
        if func.is_event:
            cls.add_event(event=Event(func._transitions, id=attr_name, name=attr_name))

    def add_state(cls, id, state: State, parent: "State | None" = None):
        if state in cls._states_set:
            return

        state._set_id(id)
        if state.parent is None:
            state._parent = parent

        if parent is None:
            cls.root_states.append(state)
            if not hasattr(cls, id):
                setattr(cls, id, state)
        else:
            parent.children.append(state)
            if not hasattr(parent, id):
                setattr(parent, id, state)

        cls._states_set.add(state)
        cls.states.append(state)
        cls.states_map[state.path] = state
        cls.values_map.setdefault(state.value, []).append(state)

        # register children
        for child_id, child in state.children.items():
            cls.add_state(child_id, child, parent=state)

        # also register all events associated directly with transitions
        for event in state.transitions.unique_events:
            cls.add_event(event)

    def add_event(
        cls,
        event: Event,
        old_event: "Event | None" = None,
    ):
        if not event._has_real_id:
            if event not in cls._events_to_update:
                cls._events_to_update[event] = None
            return

        transitions = event._transitions
        if transitions is not None:
            transitions._on_event_defined(event=event, states=list(cls.states))

        if event not in cls._events:
            cls._events[event] = None
            setattr(cls, event.id, event)

        if old_event is not None:
            cls._events_to_update[old_event] = event

        return cls._events[event]

    def _update_event_references(cls):
        for old_event, new_event in cls._events_to_update.items():
            for state in cls.states:
                for transition in state.transitions:
                    if transition._events.match(old_event):
                        if new_event is None:
                            raise InvalidDefinition(
                                _("An event in the '{}' has no id.").format(transition)
                            )
                        transition.events._replace(old_event, new_event)

        cls._events_to_update = {}

    @property
    def events(self):
        return list(self._events)

    def _leaf_states(cls) -> List[State]:
        return [s for s in cls.states if s.is_leaf]

    def _has_available_transitions(cls, state: State) -> bool:
        for s in [state] + state.ancestors():
            if s.transitions:
                return True
        return False

    def _resolve_initial_leaf(cls, state: State) -> State:
        current = state
        while current.is_composite:
            initials = [s for s in current.children if s.initial]
            if len(initials) != 1:
                raise InvalidDefinition(
                    _("Composite state '{}' has no initial child.").format(current.path)
                )
            current = initials[0]
        return current

    def _build_leaf_graph(cls) -> Dict[State, List[State]]:
        graph: Dict[State, List[State]] = {s: [] for s in cls._leaf_states()}
        for leaf in cls._leaf_states():
            transitions = []
            for state in [leaf] + leaf.ancestors():
                transitions.extend(state.transitions)
            for transition in transitions:
                target = cls._resolve_initial_leaf(transition.target)
                graph[leaf].append(target)
        return graph

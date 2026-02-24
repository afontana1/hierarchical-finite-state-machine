# Class Diagram

```plantuml
@startuml
class StateMachine {
  +model
  +state_field
  +current_state_value
  +current_state
  +send(event, *args, **kwargs)
  +activate_initial_state()
}

class State {
  +id
  +value
  +initial
  +final
  +path
  +parent
  +children
  +to(...)
  +from_(...)
}

class Transition {
  +source
  +target
  +internal
  +event
}

class Event {
  +id
  +name
  +__call__(...)
}

class TransitionList
class CallbacksRegistry
class BaseEngine
class SyncEngine
class AsyncEngine

StateMachine "1" o-- "1" BaseEngine
BaseEngine <|-- SyncEngine
BaseEngine <|-- AsyncEngine

StateMachine "1" o-- "1" CallbacksRegistry
StateMachine "1" o-- "1..*" State
State "1" o-- "*" Transition
Transition "*" --> "1" State : target
Transition "*" --> "1" State : source
Event "*" --> "*" Transition
TransitionList "1" o-- "*" Transition
State "0..1" o-- "*" State : children
State "*" --> "0..1" State : parent
@enduml
```

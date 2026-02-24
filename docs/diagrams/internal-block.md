# Internal Block Diagram (SysML)

```plantuml
@startuml
!define SYSML
skinparam componentStyle rectangle

package "StateMachine" {
  component "Engine" as Engine
  component "CallbacksRegistry" as Cb
  component "StateStore\n(state_field)" as Store
  component "StateGraph\n(states_map)" as Graph
  component "Model" as Model
}

Engine --> Cb : invoke()
Engine --> Store : read/write path
Engine --> Graph : resolve transitions
Store --> Model : persist state
Graph --> Cb : specs
@enduml
```

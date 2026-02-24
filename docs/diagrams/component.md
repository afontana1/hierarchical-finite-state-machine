# Component Diagram

```plantuml
@startuml
package "statemachine" {
  [StateMachine]
  [State]
  [Transition]
  [Event]
  [Callbacks]
  [Engines]
  [Graph/Diagram]
}

[StateMachine] --> [State]
[StateMachine] --> [Transition]
[StateMachine] --> [Event]
[StateMachine] --> [Callbacks]
[StateMachine] --> [Engines]
[StateMachine] --> [Graph/Diagram]

[Engines] ..> [Callbacks]
[Graph/Diagram] ..> [State]
@enduml
```

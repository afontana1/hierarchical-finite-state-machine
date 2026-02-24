# Sequence Diagram

```plantuml
@startuml
actor User
participant "StateMachine" as SM
participant "Engine" as Engine
participant "CallbacksRegistry" as Cb
participant "Model" as Model

User -> SM: send("event", data)
SM -> SM: create TriggerData
SM -> Engine: put(trigger)
SM -> Engine: processing_loop()
Engine -> SM: current_state (leaf)
Engine -> Engine: find transition\n(leaf -> ancestors)
Engine -> Cb: validators/guards
Cb --> Engine: ok
Engine -> Cb: before/on/after
Engine -> SM: set current_state_value\n(path)
Engine -> Cb: exit/enter callbacks\n(LCA range)
Engine --> SM: result
SM --> User: result
@enduml
```

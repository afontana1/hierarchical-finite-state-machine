# Use Case Diagram

```plantuml
@startuml
left to right direction
actor User
actor System

rectangle "StateMachine" {
  usecase "Trigger Event" as UC1
  usecase "Validate Transition" as UC2
  usecase "Execute Callbacks" as UC3
  usecase "Persist State Path" as UC4
  usecase "Render Diagram" as UC5
}

User --> UC1
System --> UC2
System --> UC3
System --> UC4
User --> UC5
@enduml
```

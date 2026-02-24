# State Diagram

```plantuml
@startuml
state "cart" as cart {
  [*] --> idle
  idle --> editing : edit
}

state "payment" as payment {
  [*] --> pending
  pending --> confirmed : confirm
}

cart.editing --> payment : review
payment.confirmed --> done : complete

state "done" as done
done : final
@enduml
```

# Object Diagram

```plantuml
@startuml
object sm as "Checkout StateMachine" {
  current_state_value = "payment.pending"
}

object cart as "State cart"
object cart_idle as "State cart.idle"
object cart_editing as "State cart.editing"
object payment as "State payment"
object payment_pending as "State payment.pending"
object payment_confirmed as "State payment.confirmed"
object done as "State done"

cart --> cart_idle : children
cart --> cart_editing : children
payment --> payment_pending : children
payment --> payment_confirmed : children

cart_idle --> cart : parent
cart_editing --> cart : parent
payment_pending --> payment : parent
payment_confirmed --> payment : parent

sm --> payment_pending : current_state
@enduml
```

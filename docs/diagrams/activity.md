# Activity Diagram

```plantuml
@startuml
start
:Receive event trigger;
:Resolve transition\n(leaf -> ancestors);
if (Transition found?) then (yes)
  :Validate guards/validators;
  if (Allowed?) then (yes)
    :Compute LCA;
    :Exit states (leaf -> LCA);
    :Run transition callbacks;
    :Enter states (LCA -> target leaf);
    :Persist state path;
  else (no)
    :No transition executed;
  endif
else (no)
  :Raise TransitionNotAllowed;
endif
stop
@enduml
```

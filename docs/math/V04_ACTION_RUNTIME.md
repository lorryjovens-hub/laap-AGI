# LAAP Mathematical Research OS V0.4

V0.4 introduces a structured action runtime. Model output is parsed as data, never executed as code.

Flow:

Model -> ActionPlanner -> ToolRegistry -> Permission -> Tool -> Evidence -> ResearchEvent -> Replay

Supported actions include SEARCH, RETRIEVE, QUERY_GRAPH, FORMULATE, CALCULATE, EXPERIMENT, FIND_COUNTEREXAMPLE, FORMALIZE_LEAN, VERIFY, REFLECT, MEMORIZE and STOP.

The arithmetic tool is deliberately AST-whitelisted. Lean execution is isolated to a temporary working directory and timeout-bound; production deployments should add OS/container isolation, resource limits and network policy before accepting untrusted artifacts.

Verification remains a firewall: only successful Lean kernel execution can emit KERNEL_VERIFIED evidence.

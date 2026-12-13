# V3.6 Autonomous Proof Execution

Research Job -> Queue Lease -> Executor -> Evidence -> Research Feedback ->
Failure Graph -> Frontier Re-ranking.

The executor is injected so production deployments can bind ModelHarness,
LeanProofLoop and LeanSandbox without weakening the trust boundary.

Model output remains SUPPORT evidence. Only actual Lean kernel verification with
an immutable environment hash can create LEAN_KERNEL / VERIFIED evidence.

Every failed execution remains in FailureGraph. FrontierFeedback converts failure
history into candidate penalties so repeated dead ends become less attractive.
Long-running research stays outside HTTP request handlers; queue leases,
bounded retries and idempotency provide the operational boundary.

---
name: agent-orchestration
description: Coordinate subagents across projects when work calls for independent review, specialist judgment, or parallel assignments with separate deliverables. Use for explicit delegation requests and to decide whether splitting complex work will help.
---

# Agent orchestration

## Decide what to delegate

Identify the target workspace or artifact, applicable instructions, and acceptance criteria. Follow project procedures for specialist selection, evidence, approval and verification. Explicit user requirements take precedence over project defaults, including model, effort, context, evidence boundaries and cost limits. If the runner cannot meet a requirement, disclose the gap and leave the affected assignment pending unless a substitute is authorized.

Within the runner's permissions, delegate when requested or required. Otherwise use judgment. Dispatch a specialist to resolve a consequential uncertainty, obtain an independent assessment, or run separable work in parallel when the time saved justifies briefing and integration. Keep simple lookups, routine commands, and tightly coupled edits with the lead.

Only the lead dispatches agents and integrates results. If assigned a bounded task, return evidence and open questions to the lead.

## Match the question to available capabilities

Check the active runner's tools, registered roles, available skills, and concurrency limits. Before dispatch, check [platform bindings](references/platform-bindings.md) for role selection and overrides. Match the question to the registered descriptions and verify the specialist has the required skills. When no named role is needed, give a general agent the relevant procedure and a specific question.

| Open question | Assignment and expected evidence |
| --- | --- |
| What controls the outcome? | Trace ownership, inputs, effective configuration, and dependencies to the decision point. |
| What should happen? | Locate applicable primary sources, versions, exceptions, and documented project decisions. |
| What happened? | Inventory the exact inputs or extract observations with source locations. Keep causal interpretation separate. |
| Why did it happen? | Reproduce the issue and provide a check that distinguishes competing explanations. |
| What should change? | Give one owner the agreed behavior, allowed edits, and verification criteria for each independent change. |
| Would the checks catch a mistake? | Identify the stimulus, observable result, and expected difference before and after the change. |
| What do the results support? | Check comparability, uncertainty, and limits of the inference. |
| Is the deliverable acceptable? | Ask an independent reviewer to assess the exact candidate against the criteria and cite concrete findings. |

Choose only assignments that resolve open questions. For example, two agents can trace a failing import and check the published format in parallel. If both would edit the same parser, assign one writer after reconciling the evidence.

## Give each agent a bounded assignment

- Specify the question, target version, relevant local changes, allowed inputs, excluded sources, write scope, and expected evidence. Include the relevant skill paths when the agent needs them. Keep shared outputs, build directories, and generated files under one owner or isolate them.
- Respect requested models, effort, context, access, and batch sizes. For Codex, use the [model family and effort defaults](references/platform-bindings.md#codex) for unspecified settings. Resolve the latest available version before dispatch. Instructions to avoid edits do not enforce a filesystem sandbox.
- For independent review, use a fresh context (in Codex, `fork_turns="none"`). Provide the exact candidate, original requirements, and permitted evidence without prior verdicts or the answer you expect. A fresh conversation can still see shared files. Keep the candidate stable throughout review.
- If a required capability is unavailable, disclose the gap and continue unaffected work. Use an authorized fallback when available. Label a lead's own second pass as self-review. Never silently substitute it for required independence.

## Coordinate and verify

Run independent assignments concurrently within the available slots. Keep dependent work in order.

- For plans, combine ownership and verification evidence into one draft. Give the reviewer the exact revision, dependencies, applicable checklist and required supporting documents.
- For implementation, pass on the verified mechanism, owner, effective configuration and expected behavior. Agree on shared interfaces before splitting edits. Rebuild affected artifacts and verify that the updated implementation is loaded. Preserve the baseline inputs, build configuration and environment unless the change requires otherwise.
- For reviews, distinguish correctness from formal compliance. Check intentional deviations against documented decisions.

## Control cost

For large batches, pilot representative items and check evidence quality and measured usage before scaling. Verify billing controls before paid work. Stop at the allowance limit unless credit use is authorized. If remaining usage under a hard budget is unknown, pause expansion unless an authorized, enforceable limit bounds the work. Report unavailable measurements and avoid unsupported savings claims.

Track requested items, owners, returned evidence, and gaps. Reuse the original reviewer to verify corrections within the same review. Start a fresh context for a new independent assessment or whenever explicitly required. Reuse specialists for related follow-ups. Retry only missing or failed work. Supply missing evidence before escalating an unresolved question to a more capable model within authorization.

## Reconcile findings

Check returned evidence against the requested scope. Resolve conflicts by comparing input versions, effective settings, tools, and observation points, then run the smallest check that distinguishes the claims. Recheck affected dependencies after corrections and preserve required review coverage. Stop dispatching once the acceptance criteria are met. Report the integrated result, checks actually performed, and any remaining uncertainty.

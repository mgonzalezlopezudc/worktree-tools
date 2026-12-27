# Specialist dispatch

Check the active tool interface and registered roles before dispatch. Project catalogs such as `MODELS.md` describe preferences. A file on disk alone does not establish that the runner exposes a role, model or setting. If a required combination cannot be verified, leave that assignment pending unless a substitute is authorized.

## Codex

For delegated work, use the following defaults unless the user or a project procedure specifies a different family or effort. Leave the lead's model unchanged.

| Assignment | Model family | Reasoning effort |
| --- | --- | --- |
| Mechanical extraction | Terra | low |
| Navigation and exploration | Terra | medium |
| Bounded implementation | Terra | high |
| Test design and verification | Sol | medium |
| Data analysis | Sol | medium |
| Standards interpretation | Sol | high |
| Complex diagnosis | Astra | medium |
| Independent review | Astra | medium |
| Architecture and design | Astra | high |
| Unresolved consequential disagreements | Astra | xhigh |

Before the first dispatch in each task, query the active runner's model list. Resolve each family independently to its newest available version. Use the runner's release labels when clear, otherwise compare numeric version components (6.10 follows 6.9). For example, a runner may offer `gpt-6.3-astra`, `gpt-6.2-sol` and `gpt-6.1-terra` as the newest members of their respective families. Use exact IDs returned by the runner. Never construct an ID or assume a family alias exists.

Honor explicit version pins, including reproducibility requirements. Treat versioned project preferences as family defaults unless a specific version is required. Verify effort support on the selected version. Keep the resolved ID and effort stable for comparable assignments within a batch and record them with the results. Recheck availability if dispatch fails. Disclose any authorized fallback or inability to verify the newest version.

Compare fixed roles with the resolved choice. If a role uses an older version, prefer an authorized configurable worker that preserves its instructions and access limits. If the runner requires inheritance or a fixed binding, disclose that constraint and honor any mandatory model requirement.

Look for project roles in `.codex/agents/*.toml` and limits in `.codex/config.toml`. When the runner supports `agent_type` and the role matches the resolved settings, select it without overrides. Prefer `fork_turns="none"` for specialist settings and require it for fresh contexts. Full-history forks share the parent's history and inherit its model and effort.

For an authorized override, verify the model and reasoning effort together. Use a configurable worker with a fresh context and the requested settings. Carry over the specialist's instructions and access limits. If filesystem enforcement is required, verify a read-only sandbox and the necessary skills. A reviewer with workspace write access can still modify files even when instructed to write only diagnostic artifacts.

## Antigravity

Check `.agents/agents/*.md` and the active subagent interface. When `invoke_subagent` exposes only tiers, use the registered tier unless an override is authorized. Report the tier actually selected. Do not infer an exact model or effort from a tier. For CLI or swarm runs with explicit model selection, use the applicable project preferences.

Check shell access as well as file-edit tools. A sandbox that allows workspace writes through `run_command` cannot guarantee a read-only review.

## Escalation

Supply missing evidence first. For a consequential question that remains unresolved, follow project preferences within the available budget. Otherwise increase effort or select a stronger available model only for that question when authorized. Preserve explicit constraints across retries.

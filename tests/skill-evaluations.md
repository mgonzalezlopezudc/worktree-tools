# Evaluating skill selection and task completion

Use the [cases](skill-evaluations.csv) to compare ARDORA and personal skills after a change. The ARDORA cases need the project profile. The global cases assume the named personal skills are installed. Record missing prerequisites separately. A catalog check can establish discovery, while a task run shows whether the guidance helps.

## Selection

Give a fresh reviewer only the enabled names and descriptions, the prompt and the setup column. Ask which skill they would open first, which others they need and where two choices overlap. Include the option to use no skill. Do not supply the expected route or scoring criteria. Use separate contexts for the original and revised catalogs. Hold the model, reasoning effort and prompts constant.

Compare the choices against the expected route, allowing a different entry point that reaches the relevant procedure. For example, a reviewer can reach a release assertion through the project audit or fixture mechanics skill. Record unnecessary loads, unresolved choices and any missed procedure separately. A selection trial measures a judgment from descriptions. It cannot establish actual reads or task success.

## Completion

For affected cases, provide the raw inputs in a disposable workspace. Run the same task with the existing profile and candidate profile. Where optional skills can be omitted, include that baseline. Keep project instructions, source revision, configuration, tool permissions and initial files fixed. Use independent sessions on the supported models and record model and effort. Repeat ambiguous cases.

For A1 and A2 use the same release build, Step1 configuration and run number. Keep separate result directories. Compare receiver counts over the entire run and check event timestamps against each requested interval. Step1 ends at 12 seconds. The 20..21 file can contain initialization even though the simulation never reached the window. For A3 include per-file start, finish and status records so the answer can distinguish ongoing work from newly scheduled fixtures. For A4 supply only the permitted test, helper and requirement.

Record actual skill reads, questions, commands and observable output. Score each run against the success criterion and the failure to avoid. Keep failed, blocked and unexecuted cases visible. Treat improved correctness as the primary outcome. Compare elapsed time or context consumption only when measured under comparable conditions.

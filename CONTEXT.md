# ProjectOS workspace

The portfolio is a library of projects. Each project has a sequence of stages.
Use lower-case kebab-case for identifiers. The CLI numbers stages in workflow order.

## Inputs
- Reference rules in `AGENTS.md` and `.agents/skills/ai-os/SKILL.md`.
- After setup, use the local preferences and the selected project returned by resume.

## Process
1. Run start for a three-stage project. For custom stages, use init followed by new.
2. Follow the stage contract. Keep evidence in that stage's output folder.
3. Save a handoff. Advance only after the user accepts the evidence.

## Outputs
In workspace/, the latest numbered Markdown session
is the project status. This keeps history and current state together. The CLI derives
the portfolio dashboard from those files. Edit the stage instructions to fit the work.
Keep the stage names and session files stable. Use a new save to correct a record.

## Check
Run `python projectos.py audit` to verify recorded file hashes, contracts and dashboard.
A human confirms that the deliverable meets the acceptance criterion.

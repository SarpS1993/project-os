# Using ProjectOS from a terminal

Run commands in the folder containing `projectos.py`. Use the project identifier printed by `brief`. For example, “Field Guide” becomes `field-guide`.

## Start and resume

```sh
python projectos.py start --name "Field Guide" --goal "Write a guide to local cycling routes"
python projectos.py focus field-guide
python projectos.py brief
python projectos.py resume field-guide
```

The first project created with `start` in an empty workspace becomes your focus. Adding another project leaves your focus unchanged. Edit `workspace/Preferences.md` to tell your assistant how you like to work.

## Save a decision

```sh
python projectos.py save field-guide --result "Compared two routes" --decision "Lead with Canal" --why "It saves six minutes" --check pending --next "Write a one-page plan"
```

Close the terminal, open another in this folder and run `python projectos.py resume field-guide`. The decision, reason and next action come from the files in your workspace.

## Approve a stage

Write your plan in `workspace/projects/field-guide/01_plan/output/plan-v1.md`. Review it against the criterion in `01_plan/CONTEXT.md`. Once you accept the plan, run the following command.

```sh
python projectos.py save field-guide --result "Plan accepted" --check pass --evidence 01_plan/output/plan-v1.md --advance --next "Draft the first route"
```

- Evidence paths start at the project folder. Use a new filename for each revision.
- A changed file stops resume. Restore the original bytes from a backup and keep any revision in a separate file.
- Use `--blocker "Waiting for feedback"` to record a delay and `--clear-blocker` when resolved.
- Use `--check pending` or `--check fail` to stay in the current stage.
- Use `--complete` in place of `--advance` on the last stage. Both require accepted evidence and no blocker.
- One person should write to a workspace at a time. A file check cannot determine whether a person approved the work.

## Choose your own stages

For an empty workspace, run `init`. Use `new` with a stage and a review criterion for each step.

```sh
python projectos.py init
python projectos.py new newsletter --goal "Publish a monthly essay" --stage outline --criterion "Approve the argument" --stage draft --criterion "Verify sources" --next "Choose a topic"
```

The `new` command leaves focus unchanged. Run `python projectos.py focus newsletter` to select this project.

## Dashboard and maps

Open `workspace/Dashboard.html` locally. **Knowledge map** links each project to its brief, latest handoff and stage instructions. **Idea map** explores topics across workspace files. Search, filter or select a node to inspect connections and available source links. Reload open pages after a refresh.

## Maintenance

| Command | Purpose |
|---|---|
| `python projectos.py weekly` | Read the last seven days of results |
| `python projectos.py refresh` | Rebuild the dashboard, Knowledge map and Idea map |
| `python projectos.py audit` | Check saved evidence, handoffs, stage instructions and all three generated pages |
| `python projectos.py save --help` | View every save option |

## Idea map

Save ideas with `python projectos.py idea SLUG --title TITLE --summary SUMMARY`.
Optional `--tags "one, two"` adds explicit topics. The file lives in
`workspace/ideas/`. You can also add a `Tags: one, two` line to a note.
After manual edits run `python projectos.py refresh`, then `python projectos.py audit`.
Setup, saves and other dashboard refreshes rebuild the map automatically.
Keep the generated HTML files private and edit the original sources only.

- The offline index uses filenames and up to 64 KiB of UTF-8 Markdown,
  plain text, RST, CSV and TSV per file. Other formats and Preferences.md
  receive metadata tags only. No OCR or binary content extraction occurs.
  Dot-prefixed files and folders, symbolic links, hard-linked files, virtual environments named venv,
  node_modules, Python caches and generated pages are excluded. Keep sensitive
  material outside workspace or in a dot-prefixed folder. Tags can reveal details.
- Up to eight frequent keywords supplement explicit tags. Title and filename
  terms receive extra weight. Common English project terms are filtered.
  Two shared topics create a possible link. Percentages measure weighted
  overlap of the two tag sets, with more weight on uncommon terms.
  They do not measure confidence. Large groups with identical tags can
  produce many links. The map uses exact words, so synonyms can be missed.
- `related QUERY` returns up to three sources ranked by matched topic weight.
  `brainstorm QUERY` adds local draft combinations when possible. Ask your
  assistant to brainstorm with the results for AI analysis.
- On every refresh, up to five drafts combine shared and distinct topics,
  prioritizing cross-project matches. Select a draft to trace both sources.
  Drafts can change and never become decisions or saved ideas automatically.
  Use the idea command to keep one. No background service or API key is needed.

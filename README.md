# ProjectOS

**Pick up where you left off, even in a new chat.**

ProjectOS saves the last decision, the reason behind it and the next step for each project. Your AI assistant can start with a short summary and open the files it needs for the current task. That can reduce the tokens spent repeating background information.

Every workspace includes a local dashboard and two interactive maps. The **Knowledge map** shows how projects, stages and handoffs fit together. The **Idea map** finds shared topics across files and suggests combinations you can explore.

Created by **Sarp** · [MIT License](LICENSE) · Built with [ICM Architect](CREDITS.md)

## Get started

You need Python 3.10 or later. No additional packages or API keys are required.

**1. Get the folder.** Use Git below or download and extract the ZIP from GitHub’s **Code** menu.

```sh
git clone https://github.com/SarpS1993/project-os.git
cd project-os
```

**2. Run one command.** If you downloaded the ZIP, open a terminal in the folder containing `projectos.py`.

```sh
python projectos.py start
```

If your system uses `python3` or `py`, use that command in place of `python`.

Enter a project name and goal. Press Enter to accept the defaults. ProjectOS creates your project folders, a brief, a session log, review criteria and a dashboard. Running `start` again preserves your work.

**3. Open `workspace/Dashboard.html` in your browser.** Both maps are ready to use offline. Select **Knowledge map** to open a project brief, stage instructions or the latest handoff. Select **Idea map** to explore tags and [try two sample ideas](#find-connections-across-your-work).

**4. Connect an AI assistant if you want one.** Use an assistant that can read local files and run commands. Paste this message.

> Read AGENTS.md. Brief me on my project and help me take the first step.

## Update an existing workspace

Back up `workspace/` before updating. For a Git clone, run `git pull --ff-only` from the repository folder. For a ZIP install, extract the latest version into a new folder and copy your existing `workspace/` into it. Then run these commands from the updated folder.

```sh
python projectos.py refresh
python projectos.py audit
```

Reopen the dashboard to see both maps. Keep all three HTML files private. The Idea map indexes files across the workspace, including filenames, titles and inferred keywords. Keep sensitive materials outside `workspace/`.

## Your first session

| When | Tell your assistant |
|---|---|
| Starting the day | “Brief me. I have 30 minutes.” |
| Making a decision | “We chose the shorter route because it saves six minutes. Save that decision.” |
| Finishing work | “I'm done. Save the result, the file we reviewed and the next step.” |
| Opening a new chat | “Read AGENTS.md. Where were we on my project?” |

To add another project, ask your assistant to create one or run the following command.

```sh
python projectos.py start --name "Field Guide" --goal "Write a guide to local cycling routes"
```

## How it works

The **AI OS** workflow manages focus, decisions, handoffs and weekly reviews across projects. **ICM Architect** gives each stage its own instructions, inputs, outputs and review criteria.

```text
workspace/
  Dashboard.html
  Knowledge-map.html
  Idea-map.html
  ideas/                 # Created when you save your first idea
  Preferences.md
  Focus.txt
  projects/
    field-guide/
      Brief.md
      CONTEXT.md
      sessions/
      01_plan/
      02_work/
      03_review/
```

Every stage has a `CONTEXT.md` and an `output/` folder. A small local program checks the project history and gives the assistant a summary. If you linked a file to a handoff, ProjectOS checks its fingerprint on resume and flags changes.

The CLI works offline. Your assistant's own data settings still apply. The workspace is excluded from Git by default. Keep a separate backup. Sessions are saved on request. Closing a chat alone does not save it.

[Command guide](GUIDE.md) · [Credits](CREDITS.md)

## Find connections across your work

Open **Idea map** on the dashboard. Select a file to explore its tags and
ranked matches. Select a tag to search the map. A dashed line indicates a
possible match or a draft's source. Drafts are local suggestions for review.

Try these commands once in a sample workspace. The first two save ideas, each with a unique identifier. They share two tags, so the map connects them. The last two commands look up related sources and suggest combinations without saving anything.

```sh
python projectos.py idea library --title "Library workshops" --summary "Teach reading through stories" --tags "learning, retention, storytelling"
python projectos.py idea football --title "Football practice" --summary "Coach players with drills" --tags "learning, retention, football"
python projectos.py related learning
python projectos.py brainstorm retention
```

Reload the dashboard and open **Idea map**. Select a draft to see its two sources. Each refresh generates up to five rule-based drafts when there are suitable matches.

Ask your assistant to brainstorm using the results. The CLI works offline and
generates draft combinations without a model. AI elaboration uses your chosen
assistant and its data settings. Review what you share with that assistant.

The local map includes filenames, topics and titles across projects. Keep
the entire workspace private. See [indexing and limits](GUIDE.md#idea-map).

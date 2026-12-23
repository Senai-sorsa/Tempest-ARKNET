# Setting up a Gemini research branch

A separate, cleaned copy of the repo that Gemini can import. Written 2026-12-23. When and how to prompt: [`USING_GEMINI.md`](USING_GEMINI.md).

**Why a branch of its own:** Gemini imports one repo or branch per chat, at most **5,000 files and 100 MB** (<https://support.google.com/gemini/answer/16176929>). A working repo is usually too large and holds things that must not leave.

## 1. What goes in

| In | Out |
| --- | --- |
| Source, configs, tests | Raw data, training sets, checkpoints, caches |
| Results as text: tables, verdicts, ledgers | Licensed data and anything derived from it that the licence covers |
| What was tried, with the reason | Locked or held-out results |
| Small condensed data that lets Gemini check an idea | Names, emails, user folders, tokens, allocation numbers |
| Logs and one-off scripts, bundled | Private notes, chat transcripts |

Root files, short and current:

- `README.md`: what the project is, where to start.
- `RESEARCH_BRIEF.md`: today's state, open problems, limits. **Refresh it first; an old brief makes old ideas.**
- `TRIED.md`: ideas and verdicts, clean failures apart from confounded ones.
- `DATA_GUIDE.md`: each data file, its units, gaps and years.
- `GEMINI.md`: standing instructions and known non-bugs.

## 2. Build it

Use a separate worktree, so the working copy is never touched. The branch has no shared history: otherwise old commits would carry the removed files along.

```bash
git worktree add --detach ../research_wt          # once
cd ../research_wt
git switch --orphan gemini-research               # once; empty branch without history
# copy in only the allowed files, from a list; never copy everything and then delete
git add <paths by name>
git commit -m "Research branch <date>"
```

For a refresh, reuse the worktree that has the branch (`git worktree list`), copy the changed files and commit on top. Something private that was once committed stays in the branch history: then build a new orphan branch under a new name and ask the user what to do with the old one.

**Too many files:** join logs and one-off scripts into a few text files, each entry starting with `##### FILE: <original path>`, plus an `INDEX.csv` (path, bundle, line). Keep real source files separate, so that `file:line` references work.

**Too large:** condense the data. Averages or a small sample, whole numbers with a scale (`int16`, value x 100, -32768 = gap), compressed `.npz`, and the scale written in `DATA_GUIDE.md`.

## 3. Check before every push

```bash
REF=gemini-research
git ls-tree -r --name-only $REF | wc -l                                   # below 5,000
git ls-tree -r -l $REF | awk '{s+=$4} END {print s/1e6 " MB"}'            # below 100
git grep -nIiE "password|api[_-]?key|secret|token|cookie|BEGIN .*PRIVATE" $REF | head
git grep -nIE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|C:.Users." $REF | head
```

Leave a margin of about 5 %. Search for the project's own locked years, station lists and licensed names too. Read every hit; a search does not see inside `.npz` files, so list their keys and years by hand.

**Push only when the user says so.** A public branch is published for good.

## 4. Give it to Gemini

1. On the desktop website: add code, paste the URL `https://github.com/<owner>/<repo>/tree/gemini-research`. A private repo needs a linked GitHub account.
2. The import is a copy. After a refresh, start a new chat or import again.
3. First message: name the state file and the 5-10 paths that matter. Anything newer than the branch goes in as a file.

## 5. Tempest-ARKNET

- The branch is `gemini-research`. After the update of 2026-12-23 (built on `20ffd438`): 4,483 files, 95.7 MB. It fits, with about 4.3 MB left.
- Out, beyond the table above: results of 2024 and later, holdout stations, absolute Earth-GRAM values, MERRA-2, `docs/notes/Global work on supercomputer.md`. The full list is in `docs/plans/HANDOVER_RULES_AND_LOCKS.md` §3 and `docs/ideas/GEMINI_BRIEF_TEMPLATE.md`.
- Run `python scripts/evidence_export.py --scan FILE` on every new text file.
- Logs are in `bundles/` with `bundles/INDEX.csv`; condensed data in `data/condensed/`; ledgers in `docs/results/evidence/`.
- `RESEARCH_BRIEF.md` there was rewritten on 2026-12-23. The older text is in `docs/results/RESEARCH_BRIEF_HISTORY_2026-12-17.md`. Refresh the brief at each update; if a prompt's state file is newer than the brief, it has to say that it wins.
- One session owns the branch's worktree at a time. Check `git worktree list` and do not touch another session's.

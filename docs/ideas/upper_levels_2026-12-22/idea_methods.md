# How we look for ideas in this run

Sources were read as search summaries, not full papers. Treat the effect sizes as indicative.

## What the outside evidence says
- Training people in creativity methods helps, but by how much is disputed: g = 0.53 in one meta-analysis of 332 effect sizes; about 0.29-0.32 in a later one after correcting for publication bias. The search found no clear winner between far and near analogies.
  [Creativity enhancement methods](https://repository.essex.ac.uk/34344/), [creativity training and publication bias](https://eprints.whiterose.ac.uk/id/eprint/209749/1/Meta_Creativity_Training_accepted_pre_format_version.pdf)
- Repeating the same open brainstorm made ideas less novel over time; constraints are reported to keep novel ideas coming.
  [Stanford GSB](https://www.gsb.stanford.edu/insights/practice-does-not-necessarily-make-perfect-when-it-comes-creativity)
- For language models: improving the best idea again and again makes the pool collapse to one kind of idea. Keep separate groups and reward difference as well as quality.
  [Diverse hypothesis search](https://proceedings.mlr.press/v306/wang26gx.html), [EvoGens](https://arxiv.org/pdf/2605.30961), [IDEAgent](https://huggingface.co/papers/2607.22375.md)
- Scoring ideas one by one is noisy; ranking them side by side in batches is suggested instead.
  [SciDER](https://arxiv.org/pdf/2603.01421)

## What this project's own history says
From `../deep_research_2026-12-21/forensics_what_worked.md`: the large gains changed **what the model learns from** (realistic target noise, new state information, training on the scored truth, several forecast models as input). Changing one or two settings had a median effect of about zero.

## The method we use
1. **Faults first.** Every idea round starts from a measured fault or an unused source of information, not from a blank page.
2. **Separate islands.** Each idea agent gets its own section of maths or science and does not see the others' ideas.
3. **Forced constraints.** Each agent must produce ideas under odd limits, for example: no neural network; use no input from below 18 km; predict from the top down; use one observation only; make the output a sound path rather than a profile.
4. **Reverse an assumption.** List what the chain takes for granted (order from bottom to top, height as the coordinate, one day at a time, Gaussian errors, reanalysis as truth) and break each one.
5. **Random items.** Draw topics at random from the assigned section, and write down the draw before looking for a link.
6. **Rank in batches** on three questions: new information or only a reshuffle? size of the fault it attacks? testable in minutes? Keep the best of each kind, not only the best overall.
7. **Test cheaply and early,** with the pass rule written first. A failed idea gets one honest repair before it is dropped, and the reason is recorded.
8. **Cross-breed** the survivors of different islands in the next round.

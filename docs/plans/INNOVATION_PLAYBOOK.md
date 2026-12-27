# Innovation playbook: from a measured failure to a tested idea

Written 2026-12-24. For both agents: the Main Queue Manager ("Main") and `claude3`. The rulebook `HANDOVER_RULES_AND_LOCKS.md` wins over this file.
It applies to every **new mechanism**. A bug-fix rerun, a dose variant of an approved row, and the jobs queued before 2026-12-24 need no blueprint.

**The path:** forensics (§1) -> one thinking move (§2) -> 8-field blueprint (§3) -> `check-blueprint` -> Crucible by the other agent (§4) -> 2-minute toy check (§5) -> plan row with its rule, opt-in code, test, `--smoke` -> `dispatch.py add`.

```bash
python scripts/queue/bridge.py check-blueprint FILE        # or - for stdin; writes nothing, so claude3 may run it
python scripts/queue/bridge.py kill-idea --id ID --code KILL_... --reason "..." --salvage "..."      # Main only
```

## 1. Zero-ideation forensics first

**Never brainstorm until you have sliced the real failure.** Four steps, in this order.

**1.1 Slice it.** Latitude x season x altitude x hour of day x tail quantile x unseen pads x flight outcome (apogee, drift, Max-Q) x pipeline seams. Use 2019-21 and the raw model. Write the gap beside its noise (seeds, stations). A gap inside the noise is not a problem to solve.

**1.2 Name the Sacred Assumptions.** What does the pipeline take for granted in that slice? Known ones, to be questioned:

| assumption | what is known |
| --- | --- |
| More static inputs will help body wind | 1-12 km wind has about 0-2 % of variance left for them: near its ceiling |
| A daily-mean climatology is a harmless blend partner | at 0-1 km it wipes out the daily wind cycle: .02-.08 left, the raw model keeps .43 / .25 |
| One shared base net serves all heights and sites | open question, iss.10 |
| One seed gives a verdict | it does not: 3 seeds decide |
| The training target is the truth | interpolated lines were once counted as truth (s1.204); near-ground targets are noisy (mr.36) |

**1.3 Name the Two-Stage Seams.** Places where two steps with separate goals meet: departure bank then fine-tune; the splice near 18 km; the climatology blend; T, pressure and density blended separately above the model top; subgrid scaling over the whole batch; three launch-day updates that compete. Ask what is lost at the seam and what one objective would look like.

**1.4 Sort the past failures.**

| label | meaning | what you may do |
| --- | --- | --- |
| `TRUE_DEAD_END` | the mechanism itself failed in a clean test, or cannot work | **hard ban.** Only its written `reopen_if` lifts it |
| `CONFOUNDED_TEST` | the test was unfair: a bug, two changes at once, wrong floor, wrong truth | rescue it **only by fixing that exact flaw**, everything else unchanged |

Where to look: `V3_CLOSED_IDEAS.md`, `docs/ideas/ideas.jsonl` (`reason: confounded`), `docs/ideas/slop_graveyard.jsonl`, `docs/results/LEDGER_REPORT.md`. Closures that rest only on an outside kit are weak evidence: a repo test may overrule them.

`CONFOUNDED_TEST` examples: low weight and wind-vector loss changed together (`gxs_loww_s100`; now two arms, mr.39 and mr.40). Tie losses with a 1,500 m floor that missed the night layer (s1.44, s1.78; fixed in dr.25). Tail limits taken from the scored truth (fixed by mr.01). Recipe changes of five settings at once.
Clean failures that stay closed: s1.175, s1.179, s1.187, s1.208, s1.212, s1.216, sl.07; pure width, depth and learning-rate sweeps; loss-only fixes without a new signal.

## 2. Three thinking moves: use exactly one

| move | do this | not this |
| --- | --- | --- |
| `ASSUMPTION_DELETER` (also: seam collapser) | remove one implicit constraint, or turn a two-stage hack into one end-to-end objective | add a stage that repairs the last stage |
| `EQUATION_IMPORTER` | bring an exact equation or identity from optimal transport, statistical mechanics, stochastic processes, boundary-layer physics, numerical PDEs, control theory or proper scoring rules **inside the model or its loss** | the same equation as a patch on finished samples |
| `CONFOUNDED_RESCUER` (also: complexity subtractor) | repair the one root flaw of a strong `CONFOUNDED_TEST`, or delete parts so that a cleaner mechanism shows | rerun it with another dose and hope |

For an imported equation, write which of its assumptions hold for a 0-80 km column and which do not.

## 3. The 8-field blueprint

All eight fields are filled **before any code or queue entry**. Keep the headings and the `key:` names, since `check-blueprint` reads them. Text may run over several lines.

| field | what must be in it |
| --- | --- |
| 1 `id_and_title` | a new slug, not in the graveyard |
| 2 `target_bottleneck` | an exact `iss.NN` or a measured failure slice, with numbers |
| 3 `thinking_move` | exactly one of the three |
| 4 `exact_math_and_mechanism` | equations, tensor shapes, and why it `FIXES` rather than `HIDES` |
| 5 `code_insertion_point_and_shipping` | exact `file:lines`, opt-in flag (off = bit for bit), ONNX without torch, bundle below 75 MB, call at most 250 ms, member 0 the same for `M=1` and `M=100` |
| 6 `graveyard_clearance` | the nearest dead or closed ideas and the difference in mechanism, not in dose |
| 7 `falsifiable_prediction` | regime, metric, size, the direction in a rocket flight, and why |
| 8 `discriminating_screen_2019_21` | the cheapest raw-first test below 1 hour on 2019-21, fit through 2018, with the PASS and FAIL rule written now |

**FIXES** means that the raw model gets better before any blend or post step. An idea that only covers a fault (spread inflation, blending, reweighting, per-site correction) is a `HIDES` backup for plan row mr.77. It is never a blueprint.

`bundle_mb` and `latency_ms` start with the number for the **whole** bundle or call after the change. The last measured state is 72.4 MB and 131 ms (P95), so about 2.6 MB are free. A training-only idea writes `0 added (training only)`.

The checker tests form and hard limits only. A complete blueprint can still be a bad idea: that is the Crucible's job.

### Blank template

```text
## 1. id_and_title
id: <FILL lower-case slug>
title: <FILL one line>

## 2. target_bottleneck
target: <FILL iss.NN or the measured slice>
gap: <FILL numbers, noise, and where you read them>

## 3. thinking_move
move: <FILL one of the three names>

## 4. exact_math_and_mechanism
equation: <FILL>
shapes: <FILL>
fixes: <FILL FIXES because ...>

## 5. code_insertion_point_and_shipping
insertion: <FILL file:line-line>
flag: <FILL name and its off value>
onnx: <FILL change to the exported graph; no torch at run time>
bundle_mb: <FILL whole bundle after the change, or 0 added (training only)>
latency_ms: <FILL whole call after the change, or 0 added (training only)>
parity: <FILL why member 0 is the same for M=1 and M=100>

## 6. graveyard_clearance
nearest: <FILL ids>
difference: <FILL mechanism, not dose>

## 7. falsifiable_prediction
metric: <FILL regime, metric, size>
flight: <FILL apogee, drift or Max-Q, with direction>
why: <FILL>

## 8. discriminating_screen_2019_21
data: <FILL years inside 2019-21, fit through 2018>
hours: <FILL below 1>
pass: <FILL rule with numbers>
fail: <FILL what closes it>
```

### Filled example

This shows the form. The design of record is plan row mr.35, which decides on its own; do not queue this example.

```text
## 1. id_and_title
id: signed-area-score-example
title: Multi-scale signed-area kernel score, so that members learn how wind and temperature turn together

## 2. target_bottleneck
target: iss.20 (no tie between wind and temperature); second: iss.07
gap: correlation of v and T at 0-1 km, 25-55 deg: balloons +.29, training targets +.32, base members +.10 (iss.20, tie_in_targets.log).
  The targets hold the tie, so the loss fails to teach it. The pair loss dr.37 closes about a third of the gap and then stops.

## 3. thinking_move
move: EQUATION_IMPORTER (signed area from rough-path theory inside a proper kernel score)

## 4. exact_math_and_mechanism
equation: channels c in {u, v, T, RH}, standardised, z >= 300 m; at scale s in {1, 2, 4} levels
  dx_i,c = tanh((x_{i+s,c} - x_{i,c}) / sigma_{s,c})
  A_pq = 1/2 sum_{i<j} (dx_i,p dx_j,q - dx_i,q dx_j,p) for the 6 pairs p < q
  phi(X) = 3 scales x (4 summed increments + 6 areas), k(X, Y) = exp(-|phi(X) - phi(Y)|^2 / (2 tau^2))
  L = 1/(m(m-1)) sum_{a != b} k(X_a, X_b) - (2/m) sum_a k(X_a, y)
shapes: samples (B, m, 4 n_h) and target (B, 4 n_h) -> phi (B, m, 30) and (B, 30) -> scalar loss
fixes: FIXES. A_pq changes sign with the order in which two variables change with height, which level-wise CRPS cannot see.
  The kernel is bounded and positive definite, so L is a proper score of phi and the raw members get the gradient. Nothing is done after sampling.
  It is proper, not strictly proper, for the whole profile; so it stands beside the CRPS and never replaces it.

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/s25_losses.py:252-262 (next to sig_weight), default in tempest/generator/train.py:136, switch lists in tempest/generator/train.py:777-778 and tempest/generator/train.py:1088
flag: levy_weight = 0.0 (off: the term is not built, bit for bit)
onnx: no change to the exported graph; the loss lives in training only, no torch at run time
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the draw of each member is untouched, so member 0 stays the same for M=1 and M=100

## 6. graveyard_clearance
nearest: bt4v1-goursat-signature, c1-sig-goursat-adapt (graveyard); sig_weight, GX1 (in the code)
difference: closed form instead of a Goursat solver, so no collapsed diagonal and no negative eigenvalue. Against GX1: bounded increments,
  antisymmetric areas only, three scales, bounded kernel instead of an energy score on raw depth-2 terms that large levels dominate.

## 7. falsifiable_prediction
metric: the v-T correlation gap at 0-1 km, 25-55 deg, falls by at least half; CRPS stays within .3 %, because each level alone is already well trained
flight: spread of drift in cold and warm outbreaks grows toward the balloon value; mean apogee hardly moves
why: warm air comes with one wind turn and cold air with the other; members that miss the tie mix the two cases

## 8. discriminating_screen_2019_21
data: balloons 2019-21, all scales and sigma fitted through 2018, raw members of the mr.16 base
hours: 0.8 (CPU: resample stored members with weights from L, no training)
pass: turning error or low-Ri excess at least 30 % smaller with CRPS within .3 %; then one paired seed under rule S
fail: smaller gain, or gain only with CRPS more than .3 % worse: no training run
```

## 4. The Crucible: author is never the critic

Every new blueprint is attacked by the **other** agent before it enters `queue.jsonl`.

| author | critic | how |
| --- | --- | --- |
| `claude3` | Main | reads `outbox/proactive_NNN.md`, writes the verdict in the plan row or the graveyard, then `bridge.py archive proactive_N` |
| Main | `claude3` | `bridge.py create --title "Crucible: ID" --file BLUEPRINT`; the answer comes in `outbox/` |
| Main while `claude3` is at its limit | Main, as a hostile second pass | write "self-critiqued, `claude3` audit owed" in the plan row; it may run. At the reset send the audit packet. A kill in the audit stops the row's later seeds |

**The critic's task is to kill it.** Go through the five gates in order. Quote the line that fails. One failed gate is enough.

| gate | kill code | kill it if |
| --- | --- | --- |
| 1 | `KILL_GRAVEYARD` | it repeats or renames a `TRUE_DEAD_END` and its `reopen_if` is not met |
| 2 | `KILL_SLOP` | impressive words without a derivation tied to a measured failure |
| 3 | `KILL_POSTHOC_OR_BLOAT` | a `HIDES` shortcut in disguise, a broken shipping gate, or a pile of untuned knobs |
| 4 | `KILL_MATH_OR_LEAK` | dead or biased gradients, collapsing variance, spread counted twice, an improper score, or a leak: 2022-23 used for choosing, station ID, raw latitude / longitude as a site key |
| 5 | `KILL_UNTESTABLE` | no clean, fast 2019-21 raw-first screen, or no result that would prove it wrong |

- Expect **60-85 %** to die, counted over the last 20. If a whole batch passes, the Crucible was too soft: run it again with "find the reason this fails". The rate tests the critic; it is not a quota. A kill without a quoted reason does not count.
- Verdicts: `KILL_...` with the reason; `REPAIR` with the exact field (once, then it is killed); `PASS` with the strongest objection that remains.
- Main logs every kill at once with `kill-idea`, including kills proposed by `claude3`. `--salvage` holds the small part worth keeping, `--reopen` what would change the verdict.
- A `CONFOUNDED_TEST` does not belong in the graveyard. It stays in `ideas.jsonl` with `reason: confounded` and its `next_variant`.

Graveyard fields: `docs/ideas/README.md`.

## 5. The 2-minute toy check, before any GPU hour

A new mechanism first has to work on toy data: CPU, at most 4 threads, about 2 minutes, nothing saved. Pick the checks that could break **this** idea:

| check | stop if |
| --- | --- |
| Gradient flow | the gradient is zero or not finite at the start, also in the real number of dimensions |
| Spread stability | from a start too narrow and one too wide, the spread does not return to the truth |
| Dependence | the correlation it should teach is not learned, or an existing one is lost |
| Conservation | hydrostatic balance or another identity of the column breaks beyond 1e-6 |
| Stacking interference | two corrections point the same way (cosine above about .5): train them together, never add them up |

Put your loss in place of `score`. As it stands, it tests the fair energy score, which passes:

```python
import torch
torch.set_num_threads(4); torch.manual_seed(0); D, B, m = 8, 256, 8

def score(x, y):                                  # x (B, m, D) members, y (B, D) truth -> scalar
    d = lambda a: (a.pow(2).sum(-1) + 1e-12).sqrt()
    return (d(x - y[:, None]).mean(1) - d(x[:, :, None] - x[:, None]).sum((1, 2)) / (2 * m * (m - 1))).mean()

L = torch.linalg.cholesky(.7 * torch.ones(D, D) + .3 * torch.eye(D))        # truth: sd 1, correlation .7
for start in (.3, 3.):
    W = (start * torch.eye(D)).requires_grad_(); opt = torch.optim.Adam([W], .03)
    for i in range(400):
        loss = score(torch.randn(B, m, D) @ W.T, torch.randn(B, D) @ L.T); opt.zero_grad(); loss.backward()
        g = W.grad.norm().item() if i == 0 else g
        opt.step()
    C = (W @ W.T).detach(); sd = C.diag().sqrt(); r = (C / sd / sd[:, None])[~torch.eye(D, dtype=bool)].mean()
    print(f"start sd {start}: first gradient {g:.3f}, sd {sd.mean():.2f} (truth 1), correlation {r:.2f} (truth .7)")
```

For interference: `torch.cosine_similarity(corr_a.flatten(), corr_b.flatten(), 0)` on the corrections of the two parts.
A toy PASS shows that nothing is broken. It is no evidence that the idea helps. Write the toy numbers in the plan row.

## 6. Idle-time auto-hunt

**When:** `claude3` has an empty `inbox/`, or Main waits on long GPU runs and all lanes are full.

1. Scan `docs/ideas/issues.jsonl`, `LEDGER_REPORT.md` and 2019-21 error slices for **unsolved problems with no current candidate**.
2. Mine what the repo already has: parts that worked inside a FAIL, `salvage` notes in the graveyard, reopen conditions that now hold. Then other fields of mathematics and physics.
3. Fill the blueprint, run `check-blueprint -` and the toy check. Try to kill it yourself.
4. `claude3` drops the **2-3 survivors** as `outbox/proactive_NNN.md` (`bridge.py propose`), never more than 5 unread. Main sends its own as Crucible packets.

Hunting ground on 2026-12-24, no strong candidate yet: body wind skill (iss.01, .02, .04); strong winds at 12-18 km (iss.03); one shared base (iss.10); fine-tuning that hurts T at 12-18 km (iss.09); sudden warmings and cold limits (iss.43); spread above 85 km (iss.38); truth for vertical wind, rain, lightning and gusts (iss.40); the edge of the regional box (iss.39); judging years used again and again (iss.34). Check `issues.jsonl` first: this list ages.

## 7. Phase 5, "next-level frontier": never stop

After 48 hours and after Phase 4 the work goes on. The verified Final V3 Candidate checkpoint stays **untouched**; a better one is a new file with a new tag.

- **Red team:** hunt deeper flaws in the candidate: joint tails, rare regimes, unseen pads, flight outcomes that no gate watches. Each finding becomes an `iss.NN`.
- **Frontier:** opt-in breakthroughs beside the candidate, through this same playbook. Zero `HIDES` shortcuts.
- If three blueprints in a row die at the same gate, go back to forensics (§1) in another slice.
- Locks do not loosen with time: no 2024-26 data, no holdout stations, no final test, no freeze, no push without the user.

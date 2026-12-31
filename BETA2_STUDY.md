# Beta 2 playtesting and refinement

The opening needs to answer three questions. Who needs help? What should
I do on this flight? Can I bring back my shots without getting killed?
Earlier feedback raised all three. Record what a new player says and what
they do separately. A win can follow two fatal hits.

## 1. Freeze the comparison

Use **1.0.0-beta.2** from [f93c1de](https://github.com/johnmulder/starfighter_echo/tree/f93c1dee47928fdbc6e5db156c5d65e580a57384)
and its [original handout](https://github.com/johnmulder/starfighter_echo/blob/f93c1dee47928fdbc6e5db156c5d65e580a57384/PLAYTESTER.txt).
Verify the draft checksums, including the 53-second First Look. Match the
Mac ZIP to Apple Silicon or Intel. Record the commit and archive checksum
with each private batch. Use a separate folder and sheet per distribution.
Leave the older Mac kits intact. Keep development builds and automated
runs out of the human sample.

Use the [archived host protocol](https://github.com/johnmulder/starfighter_echo/blob/8ba3d7636d49fc84f732ebf152875ca37582f9a2/PLAYTEST.md)
with the matching build and handout. The comparison candidate is
**1.0.0-beta.3** from [8ba3d76](https://github.com/johnmulder/starfighter_echo/tree/8ba3d7636d49fc84f732ebf152875ca37582f9a2).
Keep later builds and their handouts out of both groups.
Skip the Guided flight questions on Beta 2. Its handout tells pilots to
launch, so the first menu choice measures whether they can follow it.
Never treat it as evidence of independent discovery.

## 2. Observe two independent groups

- **Opening** — Show only the matching preview to two or three fresh
  viewers, once each. Ask what is happening and what they would do first.
  Record exact words with permission. Code the ferry at risk, the player's
  role in protecting it and a useful first action independently. Shooting
  under one relay is useful. Merely naming a key gives no plan.
- **Flight** — Start with five different first-time Mac pilots. Follow
  the 15-minute script without coaching. Record installation blocks even
  on a fallback computer. Time title and guest launch separately. Mark a
  deliberate early stop separately from an interrupted flight. Record help
  when requested and keep coached runs separate. Let the pilot stop.
- **Debrief** — Before explaining the solution, ask the three open
  questions. Score only what the pilot says before the extra armor prompt.
  Record whether they describe the threat to the ferry and each of safe
  rewind, a recording repeating shots and two relays lit together. Leave
  unclear answers unknown. Keep optional opinions and quotes private.

## 3. Score and decide

Use a private copy of the [blank sheet](playtest-sheet.csv), in session
order. Keep one anonymous code per person across groups. Use the report's
build and OS family, even if the file was supplied under a different label.
Keep a mismatched file separate until reconciled. Never reconstruct missing
permissions or interview answers from the report.

| Measure | Decision rule within a build and OS family |
| --- | --- |
| Preview | Review each account. Two similar omissions warrant a scene or briefing check. Do not turn a few viewers into a success rate. |
| Rescue | Aim for four yes answers among the first five eligible pilot sessions. Keep unknowns visible. |
| Maneuver | Same five and same target. All three components must be volunteered. A prompted answer stays separate. |
| Execution | Aim for at least 80% linked by launch three across at least five evaluable unassisted Arcade reports. Collect more fresh pilots if needed. Keep the original five interviews. |
| Friction | Inspect blocks, stops, time to first launch, training, first usable wing, voluntary rewind, changed sides and late links alongside the denominators. |

Keep installs that never reached play out of the interviews. Never replace
a pilot who played but skipped an answer with a later success. Practice
costs no campaign launch. Stop scoring at the first link or third launch.
A link stands even on a later loss. Short or interrupted runs without a
link stay unresolved. Keep changes of difficulty, assisted runs, missing
reports and no attempts visible. Treat these small samples as exploratory.

## 4. Refine and recheck

| Evidence | Reproduce and act |
| --- | --- |
| Block, crash or lost save | Pause that distribution. Check the exact package, OS and guest restoration before resuming. |
| Unclear rescue or first action | Check the opening and plan separately with audio muted and scenes skipped. Revise the first point where the goal disappears. |
| Belief that dying is required | Compare voluntary rewinds with useful wings saved after hits. Check the safe rewind cue, its duration and the save choice. |
| Wrong wing or short overlap | Try both sides, repeated sides, late arrivals and the 59/60-tick boundary. Explain which wing to keep and when to fire. |
| Link followed by a loss | Check center aiming from both sides and beam warnings. Preserve the timing and damage rules while fixing misleading instructions. |

Replay each issue on the baseline and candidate. Check keys, remaps, auto
fire, hints off, reduced motion and no-death rescues. Add regression tests
for reproducible failures. Run lint, strict types, the full branch coverage
suite and packaged startup on both Macs, Windows and Linux. Give the
**Beta 3 candidate** and its matching handout to fresh groups later.
Repeat the same questions and compare counts side by side. Record that
the candidate allows a free choice of help. Any difference could reflect
the handout as well as the game. Keep human results private and pending
until observed. Automated checks establish behavior only.

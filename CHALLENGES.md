# Challenges and pilot progression

## Goal

Give pilots a reason to fly again after rescuing Marigold. Keep everything
offline and keyboard accessible. An unlocked fighter must fly exactly like the
original, with the same white cockpit, collision radius, speed and weapons.

## Build plan

1. **Establish a pilot record.** Grade completed campaign flights from D to S
   using four visible marks. Award one each for clearing within 35 seconds,
   clearing within 28 seconds, linking by 17.5 seconds and bringing the minimum
   formation (two echoes in The Graveyard, one elsewhere). Keep the highest
   grade and union of medals independently of the fastest replay. Keep separate
   results for each mission and difficulty. Only evaluate evidence present in
   the winning flight so compatible personal bests can also count.
2. **Reward flight skills.** Give Precision for linking by 17 seconds and
   Efficiency for a minimum-formation clear within 30 seconds. Give Ingenuity
   for a mission-specific use of a recording. Show the exact condition beside
   each medal. Count each of the 15 distinct mission medals once across
   difficulties toward pilot titles. Make improvement goals visible even for
   a pilot with no records.
3. **Add a challenge hub.** Keep Launch, Continue, Campaign and Flight Academy
   accessible. Let the player pick Story, Arcade or Ace independently of the
   campaign. Explain the objective, formation, record and failure condition
   before launch. Supply flyable echoes for boss encounters. Rewind cannot
   reset a scored clock. Pause, remapping, Auto fire, Reduced motion and loss
   of window focus must work in every mode.
4. **Daily challenge.** Use the local calendar date and a stable, offline
   rotation of tested seeds to choose a mission, enemy approach and additional
   goal. Keep the date fixed during a run. Each attempt has one flight. Allow
   retries, track the fastest qualifying clear by date and difficulty, and show
   what was missed if the pilot defeated the boss but missed the objective.
5. **Boss rush.** Fly all five bosses in order with prepared squadrons. Carry
   two spare ships on Story, one on Arcade and none on Ace. A failed attempt
   consumes a spare and its time stays on the clock. Show splits between
   stages, freeze time in menus and save the fastest complete run separately
   for each difficulty.
6. **Survival.** Remove the carrier and challenge the pilot with escalating
   waves. Each minute survived adds the previous flight as a wingman. Keep
   the last three recordings, continue through successive minutes and track
   total survival time with squadron kills as a tiebreaker. Display the active
   wave and elapsed time. Exiting or restarting early earns no record.
7. **Personal best comparisons.** Offer a distinct, optional playback of a
   matching personal best in flight. Label the reference and show a timing
   comparison. It has no weapons or collision, takes no echo slot and never
   affects enemy targeting. Retain the previous reference through the results
   screen when a new flight beats it. Hide references for incompatible rules,
   missions, dates and difficulties.
8. **Hangar.** Preview and equip the original finish or earn four new designs
   through a campaign medal, a daily success, a full boss rush and a minute of
   survival. Show locked requirements, celebrate new unlocks and persist the
   chosen finish across launches. Preserve cockpit visibility and distinguish
   live ships, echoes and the personal best.
9. **Protect existing saves.** Keep new pilot data local and atomically written.
   Preserve campaign progress, best flights, story memories and existing replay
   rules. Practice, drills and demos never award records. Guest achievements
   live only in the temporary profile. Challenge attempts must not enter the
   campaign or Academy playtest counts.
10. **Verify and ship.** Test score thresholds, medal accumulation, cosmetic
    isolation, old profiles, invalid saves, repeatable daily seeds and date
    rollover. Exercise every daily variant and the rush on all difficulties,
    loss and retry paths, endless sector transitions, pause and profile changes.
    Check laptop layouts, run Ruff, strict mypy and pytest, build the native
    Apple Silicon app and verify both it and the extracted ZIP before pushing.

## Acceptance

A fresh pilot can launch any mode without a controller or a network connection,
see why a record counted and find the next attainable reward. A returning pilot
can compare a new flight with a saved one and still resume the same campaign.
Timing uses the simulation clock. No challenge clock runs in a menu.

## Verification notes

The daily test flies the live ship with the same directional, fire and focus
inputs available to a player. The game builds the accompanying echoes using
the selected seed. Each row covers four seeds on Story, Arcade and Ace. The
table reports the slowest clear, latest link and lowest kill count observed
across those 12 flights. Those extremes can come from different flights.

| Encounter | Slowest clear | Latest link | Fewest kills | Kill goal |
| --- | ---: | ---: | ---: | ---: |
| Split Gate | 26.667 s | 16.492 s | 22 | 18 |
| Blackout | 24.025 s | 16.492 s | 8 | 8 |
| The Graveyard | 22.525 s | 16.533 s | 9 | 9 |
| Fracture | 26.292 s | 16.492 s | 12 | 11 |
| Last Light, armed copy | 24.025 s | 16.492 s | 9 | 9 |
| Last Light, silent copy | 26.667 s | 16.492 s | 15 | 9 |

All 72 flights cleared. Each met the 28-second clear, 17-second link and
kill goals, giving 216 passing checks. A deliberately delayed clear missed
the time goal and earned no daily record. The next two attempts qualified,
including one that beat its prior ghost across midnight.

Keyboard tests completed all five bosses on every difficulty, charged time
for failed flights and verified that pauses and replay reviews cost nothing.
Scripted Survival runs reached five minutes on each difficulty. Separate
tests checked idle defeat, shield carryover, the rolling three-echo limit,
credit for echo kills and a lethal hit on the last tick of a sector.

All 15 medals were earned on each difficulty with simulated controls.
Returning pilots kept their recordings. A guest earned a record and left
the owner's profile unchanged. The hangar tests checked the hull silhouette
at every bank angle and cockpit visibility with an overlapping ghost.

The Apple Silicon build passed Ruff, strict mypy and 198 automated tests.
The packaged app launched in a native window with a temporary profile. The
extracted ZIP passed signature and startup checks. All 98 voice recordings
and 11 chapter scores matched their source files and decoded successfully.

These scripted runs establish reachability. For a human playtest, watch
whether a new pilot distinguishes the amber PB from an armed echo, can
explain a missed daily goal and can tell why a spare cost time. Check the
three encounters where the scripted route sometimes met the kill goal
exactly before raising any quotas.

# Blackout — From Both Sides

## Aim

Kit knows what the three flashes mean. He doesn't know who else is
watching. Let the player discover that with him. The film follows a
successful Blackout flight, before the debrief. Leave the briefing, controls,
difficulty, scoring and the timing of the playable crossing alone.

## Shooting plan

| Beat | Picture and sound | What the player learns |
| --- | --- | --- |
| Power transfer | On Marigold's bridge, Mara diverts cabin power to the bow. Sol passes on a question from the passengers. | The signal costs the ferry its lights. |
| His name | Cut to a darkening cabin. Mara answers over the intercom. A child lifts a pocket light. Two adults follow. | The pilot is her little brother. The passengers can do something for him. |
| Two short, one long | Intercut the bridge and cockpit. Put the pilot and recorded wing on the same clock as the lamp. Kit counts to himself. | The pilot's own movement answers Mara's signal. |
| Waiting | Hold the silence across the right crossing. Open the radio on the actual shield link, even when the link comes late. | Moving across the line and getting the radio back are separate events. |
| One lamp | Cut ahead to safety. Kit asks how many lights Mara switched on. Pull back from the three cabin windows to the whole ferry. Let the image linger after his reply. | He can see the passengers answering him. |

## Implementation order

1. **Reconstruct the crossing.** Read the winning poses, crossing boundary,
   echo tracks and link tick at 120 Hz. Use the simulation's pulse schedule.
   Preserve the time between signal and maneuver. If the wait runs long,
   cut forward to just before contact. Keep a short, deterministic example
   flight for saves that lack a valid clear. Label its origin on screen.
2. **Stage the two sides.** Animate the power transfer, cabin, instrument
   display, signal and final windows at laptop resolution. Keep essential
   cues legible without flashes or camera movement. Draw from scene time so
   pausing, stepping back and replaying a shot give the same result.
3. **Direct the performances.** Record Sol, Mara and Kit using their
   established voices. Match the current mix and time captions to the
   edited takes. Reuse Kit's count and Mara's first restored transmission.
   Keep local voices distinct from radio traffic. Leave space for silence.
4. **Connect the campaign and gallery.** Keep the latest successful
   campaign flight separate from personal bests. Unlock **From both sides**
   beside **Blackout** in Story scenes. Respect story settings and guest
   isolation. A missing or damaged recording must never block progression.
5. **Verify and deliver.** Check the three difficulties, early and late
   crossings, delayed links, echo slots, invalid recordings, scene controls,
   accessibility, caption fit and asset coverage. Review rendered shots
   and the audio edit. Run lint, types, the full suite with branch coverage,
   packaging and a launch check. Push the commits and inspect all platform
   jobs and their results. Fix failures and repeat the affected checks.

Use Beta 6 to distinguish this build from the Beta 5 practice build.
Preserve earlier study materials. Human playtesting stays deferred.

## Replay and verification

The nine lines run for 30.6–32.1 seconds. The cabin intercom stays local
to Marigold. Kit's count is cockpit audio. Mara's first transmission and
the soda bet in gameplay keep their original order. The final conversation
takes place after the jammer is destroyed.

The gallery reads `memory-both.gz` in the active profile, then tries
campaign bests, including assisted clears. It verifies the replay, the
mission and the crossing before showing **Flight recorder**. **Sample
flight** uses an instructor echo and a simulated clear. Neither playback
path writes scores or updates a pilot's records.

Run `make build` for the complete gate. The focused checks cover
[timing](tests/test_blackout.py), [campaign saves](tests/test_both_memory.py),
[the finished film](tests/test_both_sides.py), [the cabin](tests/test_cabin.py)
and [the matching exterior](tests/test_window_lights.py).

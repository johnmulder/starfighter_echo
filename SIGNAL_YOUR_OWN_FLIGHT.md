# The Captain’s Chair — Signal Your Own Flight

## Player experience

Watch the turn you flew as Kit from Mara’s seat. You still have one
minute to take Marigold through the danger. You can call a warning, mark
an opening or hold the lamp for your brother. You cannot change where he
flew or give Mara an Echo drive.

Keep the three original watches, their progression and their controls.
On the watch list, prefer **Your flight** when there is a verified
campaign victory. Offer **Standard** alongside it. Show the route,
difficulty and recording details before launch. Explain where to earn a
recording if none is available. Keep the existing bridge unlock order.
Use the bound controls everywhere, including on a keyboard alone.

## Watch design

| Watch | What the recorder supplies | Mara’s part |
| --- | --- | --- |
| Split Gate | Kit’s route, each echo, relay link, turret and destruction of the carrier | Flash the bow lamp to mark the opening when the armor parts. The bridge can keep working if Mara misses the chance. |
| Blackout | The actual rightward crossing, link and destruction of the jammer | Divert the cabin lights. Tap on the two short marks. Begin the long light before Kit crosses and keep it on through the crossing. A broken signal costs this watch. Wait for the recorded link before opening the radio. |
| Kestrel | The winning escort formation, lane attacks, impacts and remaining hull | Warn the deck as the first raider that gets through approaches. On a spotless run, signal thanks after the three-lane waves. Align the launch and arm the catch for arrival at 60 seconds. |

The extra Split Gate and Kestrel signals are optional. The crew remembers
the response in the closing exchange. Neither signal changes power or star
requirements. The Blackout signal remains critical. The bridge still
slows to one third speed around the lamp. Keep late contacts distinct
from the end of slow time and from the crew’s internal intercom.

## Implementation and acceptance checks

1. **Source the flight.** Retain the latest Split Gate campaign win in
   its own memory, including slower and assisted clears with scenes off.
   Reuse Blackout and Kestrel memories. Fall back to a verified, compatible
   campaign best. Reject wrong missions, seeds, Elite variants and recordings
   without required events. Keep guest storage isolated. Never replace a
   score or change a gallery selection from the bridge.
2. **Synchronize two clocks.** Re-simulate the saved controls on a separate
   field at 120 Hz. Advance it only as the watch advances. Hold both clocks
   on a decision, pause, focus loss and interrupted long hold. End the
   visible recording at its real duration. Continue the watch and ship’s
   orders to the minute. Retry with the same flight from tick zero.
3. **Make the window playable.** Draw Kit, the actual active echoes,
   hostile fire, carrier or launch and the bow lamp behind the bridge
   instruments. Show the approaching event, the exact signal window and
   the outcome. Distinguish missed and successful signals with text and
   shape, even with effects off. Use still compositions for reduced motion.
4. **Give the crew a voice.** Preserve Sol’s assignment and its payoff.
   Record new lines in the established voices. Stage short animated
   exchanges in the result window that respond to the flight and Mara’s
   actions. Keep the menu usable throughout. Avoid overlapping calls or
   external dialogue during the jam. Honor captions, mute and scenes off.
5. **Prove it works.** Exercise all three watches, both assignments,
   keyboard remapping, focus recovery, frame rates, boundary ticks, multiple
   or absent echoes, assisted and damaged saves, guest profiles and retry.
   Verify the pilot’s files stay unchanged. Review laptop-sized images
   and the final audio edit. Run Ruff, strict mypy, tests with branch
   coverage and a packaged launch. Check the four GitHub Actions jobs,
   logs and archives after pushing. Fix failures and repeat affected checks.

Use Beta 7 to distinguish these changes from the Beta 6 cinematic build.
Keep human sessions deferred and earlier study materials intact.

## Automated verification

The [keyboard tests](tests/test_signal_flight.py) fly eight combinations
of recorded events and signals at 30, 60 or 120 frames per second. Each
finishes with three stars and the original flight intact. A separate
Blackout victory reconnects at 35.07 seconds. With calls queued, Sol
waits for the link. With the reserve selected, her intercom reply plays
through the same event. Switching windows during the long flash freezes
both clocks until the player takes the switch back.

The [recording checks](tests/test_watch_source.py) cover old saves,
assisted play, damaged files and guest isolation. The [lamp and response
tests](tests/test_watch_signals.py) check the last valid tick. The
[window](tests/test_bridge_flight_view.py) and [debrief](tests/test_watch_finale.py)
tests compare rendered frames and verify the real launch hull, radio
time and speaker changes. The focused suite exercised every statement
and branch in `chair`, `watch`, `chair_view`, `console` and `watch_finale`.

For manual checks, see the [bridge guide](CAPTAINS_CHAIR.md). Whether
players notice the optional signal while routing power remains a
question for a future human session.

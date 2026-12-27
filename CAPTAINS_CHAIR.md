# The Captain’s Chair

## Design and implementation plan

Let the player take Mara’s seat on the Marigold. Kit flies outside the
windows and Sol, the engineer, works beside Mara. The captain sees one
continuous crossing. A retry starts a fresh attempt without giving Mara
an Echo drive or changing Kit’s history.

### 1. Build three playable watches

Open **The Captain’s Chair** from the title screen, even on a fresh
profile. Start at Split Gate and unlock the other watches in order.
Every watch lasts 60 seconds of ship time. There are no campaign
prerequisites. Keep all three playable after completion.

| Watch | Work on the bridge | Decision |
| --- | --- | --- |
| Split Gate | Hold the evacuation lane, protect the occupied cabins and keep a channel open for Kit. | Spend reserve power on a longer search for Kit or move the passengers behind the inner doors. |
| Blackout | Lose external radio at four seconds. Divert cabin power to the lamp. Send two short flashes and one long for Kit’s crossing. | Reconnect the passenger call line or keep the spare power on the emergency circuit. |
| Kestrel | Track the detached launch. There are 74 aboard and 12 outside. Guide its approach, prepare the bay and secure the clamps. | Send Sol to the winch or have her stay with the frightened families on the intercom. |

### 2. Make power management a playable skill

- Use **Left / Right** to route the generator between Navigation,
  Communications and Emergency. The selected circuit charges while the
  others drain. Show all three levels, upcoming work, its cost and the
  deadline. Allow the captain to switch at any time.
- Press **Z** on the requested circuit to issue the order. Give clear
  feedback for low charge and wrong selections. A missed routine order
  costs safety margin. A blackout on any circuit or a missed critical
  order ends the attempt with specific advice. Allow unlimited retries.
- During Blackout, use **X** on the signal guide. Tap twice, then hold.
  Use the same pulse times as Kit’s mission and slow the simulation
  during the sequence so the player can read and act. The internal
  intercom still works while external radio is jammed.
- Stop ship time for the command decision. Show both costs before the
  player commits. Each choice changes the remaining work, the crew’s
  response and the debrief. Preserve the original outcomes on success.
- Use a fixed 120 Hz simulation and the player’s remapped actions.
  Keep the generator independent of Auto fire. Support pause, focus
  loss, restart and return to the watch list.

### 3. Put the player on Marigold’s bridge

- Give each watch a live exterior view with the ferry, Kit and the
  approaching threats or rescue launch. Show the lamp, closing range
  and docking as actions happen. Preserve a clear instrument layout at
  laptop size and stable views with Reduced motion.
- Introduce Sol by voice. Give her practical advice, concerns of her
  own and a reaction to each command decision. Use Mara’s established
  performances. Caption every line. Keep the instruments sufficient
  to play with voice, automatic story or all sound turned off.
- Give each watch a briefing, a result showing what happened to the
  passengers and crew, and a record of the best clear. Save only bridge
  progress in the current profile. Preserve old saves, campaign choices,
  pilot awards, unlocks and replay compatibility.

### 4. Verify and deliver

Commit the simulation, presentation and integration, performances and
documentation in reviewable stages. Exercise both decisions on all
three watches with actual keyboard inputs. Check frame rates, signal
timing, resource limits, failed orders, last-second docking, retries,
remapped controls, focus loss, muted audio, reduced motion and profile
isolation. Inspect the rendered screens and voice timing. Measure line
and branch coverage, run Ruff, strict mypy and the full suite, then
build, sign-check and smoke-test the Apple Silicon app. Push to GitHub
and inspect the Actions logs on the pushed revision.

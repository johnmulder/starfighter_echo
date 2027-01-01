# The Captain’s Chair

## Bridge guide

Select a watch with **Up / Down** and start with **Z**. The clock in
the upper right counts **down**. Times in this guide count **from
launch**. Use the order countdown on the panel to time each action.

### Signal your own flight

With a matching campaign win, the watch starts in **Your flight**.
Check the recorded difficulty and flying time above the briefing.
Use **Left / Right** on the watch list to switch to **Standard** or back.
Standard uses a scripted crossing and works on a fresh profile.

The bridge looks for your last campaign victory, then a compatible
personal best. Assisted wins count. The recordings for Split Gate,
Blackout and The Convoy live in `memory-home.gz`, `memory-both.gz` and
`memory-docking.gz`. The Convoy supplies Kestrel’s escort. If a recording
is missing or incompatible, win that mission again to replace it.

Kit flies the route you recorded, down to the moment combat ends.
Mara still has a full minute of work. The two clocks pause together.
Retry starts the same flight from the beginning. Nothing on the bridge
can change a campaign result.

### First watch

1. Start Split Gate with Navigation selected. When the evacuation order
   appears, press **Z**. The order costs 20 percentage points.
2. Leave Navigation charging for a moment. Then tap **Right** to route
   power to Comms before the next order. The controls wrap, so either
   other circuit is one tap away. Press **Z** again when prompted.
3. Watch the three gauges while you work. The selected circuit gains
   16 points per ship second. The other two each lose three points per
   second, or four in Kestrel. You can switch any time. An early order,
   a wrong circuit or an off-center docking attempt spends nothing.
4. At 28 seconds the clock stops. Compare the two assignments, then
   use **Up / Down** and **Z** to choose. Sol connects the spare cell to
   that circuit for 20 ship seconds, keeping it from draining. You still
   have to pay for and confirm the new critical order. Listen for Sol’s
   reply once the work is done.

On a recorded Split Gate watch, the lamp prompt counts down to the
moment the relays link. Tap **X** on **Mark the gap** to flash Kit.

### Blackout

The jammer blocks external calls at 4 seconds. Sol can still talk on
the intercom. Select Emergency and confirm the diversion between 5
and 10 seconds. Follow the gold cursor on the bow lamp guide. Tap **X**
once in each short band, then hold **X** on the third until the guide
reads **Signal sent**. Release between taps.

The three marks correspond to Kit’s 12.5, 13.25 and 14 second signals.
Ship time runs at one third speed from 10 to 16.5 seconds. Each mark
accepts a press up to one real second early or late, with one exception.
On **Your flight**, start the long light in its band **before** the
diamond marked **KIT**. Keep holding to the end of the bar, which depends
on the recorded difficulty. If switching windows interrupts the long
flash, resume and hold **X** again.

The radio returns when your relays actually linked. If the jammer is
still active at the decision, you can queue passenger calls. Sol waits
for contact and your order before connecting the first caller.

### Kestrel

Kit covers the launch. Your job is to match its course, prepare the
bay and catch it. The alignment orders run from 36 to 41 seconds on
Navigation and 56 to 60 on Emergency. Press **Z** as the diamond crosses
the center bracket. Each order gives you more than one chance.

| Sol’s post | Critical order cost | Time in the bracket per pass |
| --- | --- | --- |
| Winch | 38% Emergency | 1.1 s |
| Comms with the families | 26% Comms | 0.68 s |

If your escort took damage, tap **X** on **Warn deck** before the
first impact. On a clean run, **Flash thanks** follows the last
three-lane wave. On either recording the catch arms the clamps and
Kestrel docks when the clock reaches zero.

### Scores, retries and settings

The extra Split Gate and Kestrel signals change the closing dialogue.
They cost no charge and have no effect on stars. Blackout still needs
all three flashes. Both flight options share a best rating per watch.

A clear earns one star. Complete every order for two. To earn three,
also finish with at least 35% on every circuit. Three missed routine
orders, one missed critical order or any empty circuit ends a watch.
**Esc** during play opens Resume, Restart watch and Watch list. At a
decision or result, **Esc** returns to the list.

The best rating for each clear stays in `bridge.json`. Guest sessions
use their own temporary records. Bindings follow **Remap controls**.
Auto fire has no effect on orders. **Voice** at zero keeps captions.
Turning **Story scenes** off silences crew dialogue and hides its
captions. **Reduced motion** keeps the essential timing guides moving.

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

## Verification of the original watches

See [Signal your own flight](SIGNAL_YOUR_OWN_FLIGHT.md) for the recorded
watches and their acceptance checks.

The 27 focused tests exercise the [simulation](tests/test_watch.py),
[animated view](tests/test_chair_view.py) and [keyboard and audio
paths](tests/test_chair.py). The four new game modules reached 100%
statement and branch coverage. Both choices earned three stars on all
three watches. Runs at 30, 60 and 120 frames per second used the same
ship clock. They included remapped keys, Auto fire, Reduced motion,
muted voices and disabled story dialogue.

The 21 new recordings include eight performances by Mara and thirteen
by Sol. Sol answers a decision only after the player completes its
critical order. Existing recordings cover the lamp diversion, renewed
radio contact and Kestrel’s approach.

An additional scripted run drew every frame at 1920 × 1080 with input
sampled at 30 Hz. Frame times include input, simulation and offscreen
drawing. They exclude window scaling, display presentation and physical
input latency.

| Watch | Frames drawn | 95th percentile |
| --- | ---: | ---: |
| Split Gate | 1,800 | 2.05 ms |
| Blackout | 2,190 | 2.15 ms |
| Kestrel | 1,800 | 1.93 ms |

For a human playtest, check whether a new captain can explain which
circuit will drain next, send the long flash without coaching and
predict what the second winch will change. The scripted runs do not
measure first-time player success.

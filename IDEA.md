# Starfighter Echo

*Single-player arcade shooter · 60-second flights · One pilot, up to four ships*

> You die at 22.5 seconds. On the next flight, you watch yourself make the
> same beautiful turn, open a hole in the enemy formation and disappear.
> This time you're there to fly through it.

A failed flight can become a wingman. The question for the pilot is
**what could I do on this flight that would make the next one possible?**

This design brief follows the original Split Gate concept. See the
[player guide](README.md) for the full game and [campaign notes](CAMPAIGN.md)
for how later missions build on the idea.

## Split Gate

A carrier has locked its main gun on the last ferry out of Lumen. You
have one minute to destroy its core. Here is one way to play on Arcade.

**Flight one.** Fire from launch, break left and hold Focus under the left
relay. When the relays come online at 16 seconds, a line lights up from
your wing to the core. The right wing stays dark. At 20.5 seconds the
turret marks your position. You stay put. Two seconds later the beam
catches you.

**Flight two.** Save that flight and break right. A blue outline peels
away to the left, tracing your first turn. Both relays light up at
16 seconds. Half a second together opens the armor. Release Focus, cross
to the middle, then focus fire on the turret and core. You can destroy
the turret before it fires. At 22.5 seconds your wingman disappears anyway.

**Another way to win.** If you stayed right and lost that ship too, save
both flights. Let the echoes hold the wings while you attack the turret
from launch. When the armor opens, you're already lined up for the kill.

## How a sortie works

- Each launch resets the battlefield and the clock. A campaign sortie
  starts with no echoes and can hold three. The first three missions allow
  unlimited retries. Fracture and Last Light limit relaunches per sortie.
- The white cockpit diamond is vulnerable. One hit ends an Arcade or Ace
  flight. Story gives you two shields. To win, destroy the core by the
  60-second deadline and survive the final tick.
- Hold Rewind for 0.6 seconds to end a recording early. Release it sooner
  to cancel. On retry, keep or discard the new flight. If all slots are
  full, choose which echo to replace.
- Boss records rank the winning flight by clear time, then by fewer
  echoes. Review the flight, isolate ships or take control for unscored
  [practice](TACTICS.md).

### What an echo remembers

| Fixed in the recording | Resolved on each flight |
| --- | --- |
| Position, bank and Focus at each tick | Which enemies are still in the firing line |
| Each shot's origin, velocity and launch time | Hits, damage and relay links |
| The tick when the ship fades | Whether the original threat still exists |

Echoes pass through ships and bullets. Their weapons do full damage, and
shots keep flying after the echo fades. Each recording contains one pilot's
flight, so saving a pass never duplicates its wingmen. Escorts can lock
onto the live cockpit. The Hunter in Fracture can mark an echo's position.

## Controls and presentation

Use a fixed overhead 16:9 playfield. Keep the carrier high enough to leave
room for a lane change. Artwork banks into turns while the cockpit responds
immediately. Diagonal movement has the same speed as movement on one axis.

| Action | Keyboard | Controller defaults |
| --- | --- | --- |
| Move | Arrows | Stick or D-pad |
| Fire a spread | Hold Z | Hold button 1 |
| Slow down and converge fire | Hold X | Hold button 2 |
| Rewind | Hold R | Hold button 3 |
| Pause | Esc | Start or button 8 |

Players can remap all eight controls. With Auto fire on, hold Fire to
stop shooting. The campaign needs only a keyboard.

The visual reference is a long exposure over the night side of a planet.
Sunlight catches the carrier's ribs as three earlier flights leave thin
arcs behind a white ceramic interceptor.

- **Depth.** Layer lit ship renders, articulated armor, moving shadows and
  drifting debris over a flat playfield.
- **Readability.** Distinguish the solid pilot from outlined echoes by
  the white cockpit diamond, broken echo trails and slot stripes. Draw
  hostile rounds over smoke and friendly fire. Check contrast in grayscale.
- **Timing.** Mark relay hits on the three echo bars. At the link, cut
  the engine rumble for half a second as the armor opens. The clock keeps
  running.
- **Rewind.** Pull the last second of tracers into the cockpit and trace
  saved routes at launch. Reduced motion skips the rewind transition.
- **Music.** Score one minute in 30 bars of 4/4 at 120 BPM. Each occupied
  echo slot adds a part that fades with its ship. Let players
  adjust music, effects, voices, shake, flashes and trails independently.

## Design and test targets

Run the Python and pygame-ce simulation at 120 ticks per second, independent
of rendering and input devices. A full flight spans 7,200 ticks. Save the
mission rules, difficulty, seed, winning inputs and echo tracks together.

Use `make check` for Ruff, strict mypy and pytest. Check that replay state
matches at each tick with inputs stepped at 30, 60 and 120 frames per
second. Cover early rewinds, full slots, simultaneous hits, pause and a
destroyed turret. Build and verify [standalone packages](PLATFORMS.md)
on macOS, Linux and Windows.

The original hardware targets are steady 60 fps at 1080p on an M3 Max
with all four ships firing, low input latency and an 8BitDo Arcade Stick
that works through menus, flight, replay and reconnection. Measure these
on hardware. Aim for under a second from death to control on a quick
retry with a free slot and no intervening scene.

For [uncoached playtests](FLIGHT_ACADEMY.md), look for four of five new
pilots linking within three launches. Can they explain why the armor
opened, replace a weak recording and review a clear? The strongest sign
is a pilot choosing a less useful route now to set up the next flight.

## Playable expansion

In [The Convoy](CONVOY.md), a rescue ship crosses the arena under attack from
three directions. An echo can cover part of the journey, but each old
death leaves a gap. The player must remember *when* to take over as well
as *where* to fly.

Keep the game small and offline. Defer multiplayer, equipment trees and
permanent upgrades. The reward for a better flight is getting to fly beside it.

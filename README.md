# Starfighter Echo

**Open [Starfighter Echo.app](dist/Starfighter%20Echo.app) on an Apple Silicon Mac.**
Double-click the app in Finder. It includes the game, Python, pygame-ce, art and sound. You can move the app anywhere and play offline with just the keyboard.

## Fly Split Gate

Use the arrow keys to choose **Launch sortie**. Tap **Z** to select it, read the flight plan, then press **Z** again to fly.

| Key | In flight |
| --- | --- |
| Arrows | Move. Only the white cockpit diamond can take a hit. |
| Z | Hold to fire. |
| X | Hold to move slowly and tighten your shots. Keep holding Z to fire. |
| R | Hold for 0.6 seconds to end this recording. Release early to cancel. |
| Esc | Pause, see controls, change settings or leave the sortie. |

**First flight.** Hold Z and X under the center turret to silence its beam. Let the first orange rounds pass. Move under either wing and keep firing when the clock reaches **16 seconds**. Once that relay lights up, keep shooting for a few seconds. Hold R, then choose **Save echo & fly**. A destroyed ship can become an echo too.

**Next flight.** Take the other side. The gold section on an echo's bar shows when it fired into a relay. Hit both relays together for half a second, then shoot the center core until it breaks. Stay alive and finish before 60 seconds. Each echo repeats its own flight and shots. It cannot intercept enemy fire. If all three slots are full, choose an echo to replace or discard your latest flight.

**After a clear.** Review the flight with Z to play or pause, Left and Right to scrub, Up and Down to isolate ships, and Esc to return. Your fastest clear is saved automatically, with fewer echoes breaking ties. Start a new sortie for an empty squadron. Settings and the best replay are stored in `~/Library/Application Support/Starfighter Echo/`.

**Settings** lets you adjust the mix, shake, flashes, trails and reduced motion. Choose **Remap controls**, pick the keyboard or controller column, select an action and press its new binding. Conflicting bindings swap. SDL joysticks and controllers are optional. By default, use the stick or D-pad, the first three buttons and Start (button 8 on unmapped sticks).

## Development

The included app runs on its own. For source changes, use Python 3.13, uv and Make.

- `make install-dev` installs the locked project environment.
- `make play` starts the game from source.
- `make check` runs Ruff, strict mypy and pytest, including a keyboard-only clear.
- `make build` runs the checks, builds the Mac app, verifies its local signature and runs a headless launch and firing check. The local build is ad-hoc signed and has no Apple notarization.

The simulation in `echo/sim.py` advances at 120 ticks per second. Replay files pair the winning inputs with independent echo poses and volleys, the mission version and seed. Replays play silently so they can be scrubbed in either direction.

[Art notes](ART.md) include the two background prompts. Run `.venv/bin/python tools/models.py` and `.venv/bin/python tools/model_icon.py` to re-render the ship models and icon. The score uses four synchronized 60-second parts at 120 BPM. Each echo's part drops out when it fades. Music and effects were created with Sound. The font licenses for Barlow, Tomorrow and IBM Plex Mono are in `echo/assets/fonts`.

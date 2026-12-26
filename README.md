# Starfighter Echo

**On an Apple Silicon Mac, double-click Starfighter Echo.app in Finder.** It includes the game, Python, pygame-ce, art and sound. You can move it anywhere and play offline with just the keyboard. If you cloned this repository, follow [Development](#development) to run from source or build the app.

## Fly Split Gate

Mara is flying the last ferry out of Lumen with 86 people aboard. You play her brother Kit. By the time you reach the carrier, you have one minute to stop its main gun. Every time the Echo drive rewinds that minute, you remember the previous flights. Mara only knows what she's seen on this pass.

Use the arrow keys to choose **Launch sortie** and tap **Z**. After the opening scene, read the flight plan and press **Z** to fly.

### Story scenes

**Last ferry** plays at launch, **Afterimage** when you first save an echo, and **Porch light** when you win. The first two play once per session. Mara's plan depends on your first recording. Radio calls during play react to the flight, and the retry screen shows Kit's flight log or Mara's last transmission.

The closing scene uses the paths and timings of the winning flight. You can watch any chapter from **Story scenes** on the main menu. When replayed there, **Porch light** uses your personal best or a prerecorded clear if you haven't won yet.

Kit and Mara speak in all three scenes, during combat and on the retry screen. If you retry immediately after Kit's first death, his reaction follows you into the next scene or flight. His responses change as he remembers more attempts. Some retries are quiet. Captions stay on screen while music and effects dip under the dialogue. Set **Settings → Voice** to adjust speech independently or choose **0%** for captions alone. All dialogue is bundled for offline play.

Scenes advance automatically. Use **Z** or **Right** for the next line, **Left** to hear the previous line again and **Esc** to skip a scene. Switching to another window pauses the scene and audio. In **Settings**, enable **Reduced motion** for still shots or turn **Story scenes** off to skip all automatic scenes and radio dialogue.

### Flight controls

| Key | In flight |
| --- | --- |
| Arrows | Move. Only the white cockpit diamond can take a hit. |
| Z | Hold to fire. |
| X | Hold to move slowly and tighten your shots. Keep holding Z to fire. |
| R | Hold for 0.6 seconds to end this recording. Release early to cancel. |
| Esc | Pause, see controls, change settings or leave the sortie. |

**First flight.** Hold Z and X under the center turret to silence its sweep. The carrier's main gun still charges until you destroy the core. Let the first orange rounds pass. Move under either wing and keep firing when the clock reaches **16 seconds**. Once that relay lights up, keep shooting for a few seconds. Hold R, then choose **Save echo & fly**. A destroyed ship can become an echo too.

**Next flight.** The gold marks on an echo's bar show when it hit a relay. An **L** or **R** means it can hold that wing for the required half second, including shots still in flight when it disappears. Take the opposite wing. Hit both relays together for half a second, then shoot the center core until it breaks. Stay alive and finish before 60 seconds. Each echo repeats its own flight and shots. It disappears at the original endpoint even if you prevent the attack that killed it. It cannot intercept enemy fire. If all three slots are full, choose an echo to replace or discard your latest flight.

**After a clear.** Review the flight with Z to play or pause, Left and Right to scrub, Up and Down to isolate ships, and Esc to return. Your fastest clear is saved automatically, with fewer echoes breaking ties. Start a new sortie for an empty squadron. Settings and the best replay are stored in `~/Library/Application Support/Starfighter Echo/`.

**Settings** lets you adjust the mix, shake, flashes, trails and reduced motion. Choose **Remap controls**, pick the keyboard or controller column, select an action and press its new binding. Conflicting bindings swap. SDL joysticks and controllers are optional. By default, use the stick or D-pad, the first three buttons and Start (button 8 on unmapped sticks).

## Development

The included app runs on its own. For source changes, use Python 3.13, uv and Make.

- `make install-dev` installs the locked project environment.
- `make play` starts the game from source.
- `make check` runs Ruff, strict mypy and pytest, including a keyboard-only clear.
- `make build` runs the checks, builds `dist/Starfighter Echo.app`, verifies its local signature and tests the opening, launch and firing in the packaged game. The local build is ad-hoc signed and has no Apple notarization.

The simulation in `echo/sim.py` advances at 120 ticks per second. Replay files pair the winning inputs with independent echo poses and volleys, the mission version and seed. Replays play silently so they can be scrubbed in either direction. The chapter menu's sample recording, `echo/assets/story/approach.gz`, uses this same format. It contains a clear with three echoes lasting 18, 20 and 7 seconds.

[Art notes](ART.md) include the prompts for the backgrounds and portraits. Run `.venv/bin/python tools/models.py`, `.venv/bin/python tools/cinema_models.py` and `.venv/bin/python tools/model_icon.py` to re-render the gameplay ships, cinematic models and icon. The animated sequences in `echo/cinema.py` follow the dialogue and audio clock in `echo/story.py`.

Each chapter has its own instrumental cue. The flight score uses four synchronized 60-second parts at 120 BPM. Each echo's part drops out when it fades. The voices, music and effects were generated with Sound. Each script entry in `echo/dialogue.py` matches a mono FLAC recording in `echo/assets/voices`. The voice takes were edited for timing, tone and level. The font licenses for Barlow, Tomorrow and IBM Plex Mono are in `echo/assets/fonts`.

# Starfighter Echo

**On an Apple Silicon Mac, double-click Starfighter Echo.app in Finder.** It includes the game, Python, pygame-ce, art and sound. You can move it anywhere and play offline with just the keyboard. If you cloned this repository, follow [Development](#development) to run from source or build the app.

## Start or resume the campaign

Mara is flying the last ferry out of Lumen with 86 people aboard. You play her brother Kit. Every time the Echo drive rewinds a minute, you remember the previous flights. Mara only knows what she's seen on this pass. Beyond the gate, something else starts remembering too.

Press **Down** once and **Z** on the title screen to open **Campaign**. The board selects your furthest unlocked mission. Press **Z** to start it, then **Z** on the flight plan to fly. **Launch sortie** on the title screen always starts Split Gate. Both routes count toward campaign progress.

- Use **Up / Down** to revisit a mission. Press **X** for Kit's private log or **R** to watch your best flight for the selected difficulty. **Esc** goes back.
- Use **Left / Right** on the board or flight plan to change difficulty. **Story** absorbs two hits per flight. **Arcade** keeps the original one-hit rule. **Ace** adds waves and faster incoming fire. Each difficulty has its own best flights. Unlocks carry across all three.
- Choose **Next mission** after a win to continue. Leaving a sortie clears the active recordings. Completed missions, discovered endings, best flights and settings persist. An existing Arcade clear of Split Gate unlocks Blackout.

### Story scenes

**Last ferry** opens Split Gate. **Afterimage** plays the first time you save an echo there each session. Mara's plan depends on your recording. **Porch light** uses the paths and timings of your winning flight. The story gallery uses a personal best or a bundled clear to replay that scene.

Four more animated briefings follow Kit and Mara along the escape route. Kit's response before the last fight depends on how often you've lost a ship. After the fight you decide what happens to the drive, even with automatic scenes disabled. Clear Last Light again to make a different decision. Both endings can be kept in **Story scenes**.

Kit and Mara speak in the nine scenes, during combat and on the retry screen. Radio calls react to events in flight. Captions stay on screen while music and effects dip under the dialogue. Set **Settings → Voice** to adjust speech independently or choose **0%** for captions alone. All dialogue is bundled for offline play.

Scenes advance automatically. Use **Z** or **Right** for the next line, **Left** to hear the previous line again and **Esc** to skip a scene. Switching to another window pauses the scene and audio. In **Settings**, enable **Reduced motion** for still shots or turn **Story scenes** off to skip all automatic scenes and radio dialogue.

### Flight controls

| Key | In flight |
| --- | --- |
| Arrows | Move. Only the white cockpit diamond can take a hit. |
| Z | Hold to fire or enable **Settings → Auto fire** to fire continuously. |
| X | Hold to move slowly and tighten your shots. Keep holding Z to fire. |
| R | Hold for 0.6 seconds to end this recording. Release early to cancel. |
| Esc | Pause, see controls, change settings or leave the sortie. |

### Your first two flights

**First flight.** Hold Z and fly left until you are under the relay. Hold X once lined up. Keep firing when the clock reaches **16 seconds**. Around 18 seconds, hold R, then choose **Save echo & fly**. A destroyed ship can become an echo too.

**Next flight.** The gold marks on an echo's bar show when it hit a relay. An **L** or **R** means it can hold that wing for the required half second, including shots still in flight when it disappears. Take the opposite wing. Hit both relays together for half a second, then shoot the center core until it breaks. Stay alive and finish before 60 seconds. Each echo repeats its own flight and shots. It disappears at the original endpoint even if you prevent the attack that killed it. It cannot intercept enemy fire. If all three slots are full, choose an echo to replace or discard your latest flight.

**After a clear.** Review the flight with Z to play or pause, Left and Right to scrub, Up and Down to isolate ships, and Esc to return. Your fastest clear is saved automatically, with fewer echoes breaking ties. Saves live in `~/Library/Application Support/Starfighter Echo/`.

**Settings** lets you adjust the mix, shake, flashes, trails and reduced motion. Choose **Remap controls**, pick the keyboard or controller column, select an action and press its new binding. Conflicting bindings swap. SDL joysticks and controllers are optional. By default, use the stick or D-pad, the first three buttons and Start (button 8 on unmapped sticks).

### Mission tips

Every sortie starts with a fresh squadron. Release X when crossing between lanes to move at full speed. The clock counts up. Fire before you reach 16 seconds so your shots arrive as the switches open.

| Mission | Flight plan |
| --- | --- |
| Split Gate | Record one wing and take the other yourself. Once linked, move to the center and focus fire through the turret into the core. |
| Blackout | Only an echo can operate the left switch. Record it even though it stays dark on your first pass. Fly right yourself. The radio cuts out at 4 seconds and returns when you link both switches. |
| The Graveyard | Save a left recording and a separate right recording. Fire from 16 to 18 seconds in both. On your third flight stay in the middle, destroy the turret early and keep firing during the link. |
| Fracture | Start both passes with two seconds of fire down the middle. Record the left, then fly right. The hunter marks a recorded position every five seconds. Leave the ring before the strike. Cut back to center around 19 seconds. |
| Last Light | Record one wing. On the next pass start in the middle and let the red copies fire into the empty lane. Move to the opposite wing around 14 seconds. Return to center after the link. |

The first three missions allow unlimited rewinds. On Arcade, Fracture allows six and Last Light allows five. Story adds three to each limit and Ace subtracts one. Relaunching costs a rewind even if you discard the flight. At zero you can still win on the current flight. **Restart sortie** restores the full allowance and empties the echo slots.

## Development

The included app runs on its own. For source changes, use Python 3.13, uv and Make.

- `make install-dev` installs the locked project environment.
- `make play` starts the game from source.
- `make check` runs Ruff, strict mypy and pytest, including all 15 mission and difficulty combinations, keyboard navigation and both endings.
- `make build` runs the checks, builds `dist/Starfighter Echo.app`, verifies its local signature and tests the campaign menu, opening, launch and firing with a temporary profile. The local build is ad-hoc signed and has no Apple notarization.

The simulation in `echo/sim.py` advances at 120 ticks per second. Replay files pair the winning inputs with independent echo poses and volleys, the mission version and seed. Replays play silently so they can be scrubbed in either direction. The chapter menu's sample recording, `echo/assets/story/approach.gz`, uses this same format. It contains a clear with three echoes lasting 18, 20 and 7 seconds.

[Art notes](ART.md) include the prompts for the backgrounds and portraits. Run `.venv/bin/python tools/models.py`, `.venv/bin/python tools/cinema_models.py` and `.venv/bin/python tools/model_icon.py` to re-render the gameplay ships, cinematic models and icon. The animated sequences in `echo/cinema.py` and `echo/films.py` follow the dialogue and audio clock in `echo/story.py`. See the [campaign plan and verification notes](CAMPAIGN.md) for the scope and playtest protocol.

Each chapter has its own instrumental cue. The flight score uses four synchronized 60-second parts at 120 BPM. Each echo's part drops out when it fades. The voices, music and effects were generated with Sound. Each script entry in `echo/dialogue.py` matches a mono FLAC recording in `echo/assets/voices`. The voice takes were edited for timing, tone and level. The font licenses for Barlow, Tomorrow and IBM Plex Mono are in `echo/assets/fonts`.

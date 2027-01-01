# Starfighter Echo

You’re Kit, escorting your sister Mara’s ferry out of Lumen with 86 people aboard. You have 60 seconds to destroy each boss. Save a flight as an **echo** and it will fly and fire alongside you on the next attempt. You can bring up to three echoes.

## Play on a laptop

Open the latest successful [CI run on main](https://github.com/johnmulder/starfighter_echo/actions/workflows/ci.yml?query=branch%3Amain) while signed in to GitHub. Under **Artifacts**, choose the archive for your operating system and processor. Extract the entire archive. The game runs offline with just a keyboard.

| System | Launch |
| --- | --- |
| macOS | Choose `arm64` for Apple Silicon or `x86_64` for Intel. Unzip and open **Starfighter Echo.app** in Finder. The CI build is ad hoc signed and unnotarized. |
| Windows | Choose **Extract All** on the ZIP. Open **Starfighter Echo.exe** inside the extracted folder. Keep `_internal` beside it. The executable is unsigned. |
| Linux | Extract the `.tar.gz` with `tar -xzf` followed by the archive name. In the extracted folder run `./"Starfighter Echo"`. Keep `_internal` beside it. |

Read **START HERE.txt** beside the extracted app or launcher for the build version, signature status and save location. If the operating system blocks launch, leave its protections in place. Back up your [pilot folder](#saved-data) with the game closed before upgrading.

If you cloned the repository, you can [run from source](#development).

Use the arrows to navigate, **Z** to select and **Esc** to go back. This guide uses the default keys. Remapped controls appear on screen.

## Learn to fly

Choose **Launch sortie** to start Split Gate. You’re Kit. Your sister Mara needs a path through the blockade for the last ferry out of Lumen. On the flight plan, press **Z** to launch, **R** to rehearse both flights with Mara and a training shield, or **X** for **Flight Academy**.

### Flight controls

| Key | Campaign and simulator |
| --- | --- |
| Arrows | Move. Keep the white cockpit diamond clear of enemy fire and ships. |
| Z | Hold to fire. With **Auto fire** on, hold to stop firing. |
| X | Hold to focus. You move more slowly and your shots converge. Release to cross lanes quickly. |
| R | Hold for 0.6 seconds at normal speed to rewind. Release early to cancel. |
| Esc | Pause, review controls, change settings or leave. |

In **Settings → Remap controls**, choose the keyboard or controller column, select an action and press its new binding. Conflicting bindings swap. Optional controllers use the stick or D-pad, buttons 1–3 and Start (button 8 on unmapped sticks).

### Your first two flights

1. **Record one wing.** Hold **Z** from launch. Fly left, then hold **X** under the relay. Keep firing as it opens at 16 seconds. **LIT** means your fire is reaching that relay. Around 18 seconds, while still safe, hold **R** until you rewind and choose **Save echo & fly**. You can also save a flight that ended in a hit.
2. **Take the right wing.** Fire under the opposite relay while the echo repeats your first flight. Keep both relays lit together for half a second. Once the armor opens, cross to the center and focus fire through the turret into the core. Survive the killing shot and finish by 60 seconds.

Gold ticks on an echo’s bar mark recorded relay hits. **L** or **R** indicates a possible half-second hold, including shots still in flight when the echo fades. Echoes disappear at their recorded endpoints, even if you destroy the weapon that killed them. They cannot block enemy fire.

If all three slots are full, replace an echo or discard the new flight. **X** on the retry screen opens **Flight analysis** with the final frame, cause, hits, best overlap and advice for the highlighted choice. Press **R** there to preview the [next formation](#replay-and-tactical-planning). **Settings → Adaptive hints** controls campaign guidance in flight, retry tips and coaching for repeated mistakes.

### Flight assists

On the title screen, choose **Settings → Flight assists** before a campaign sortie. Use Left or Right to adjust a setting. The defaults keep the original rules.

| Setting | Effect |
| --- | --- |
| Flight speed | Use 100%, 80% or 60%. Pilot, enemies, echoes and mission clock slow together. The rewind hold takes 0.6, 0.75 or 1 real second respectively. |
| Aim assist | Hold Focus and fire near a target lane. Release movement to align. Steering always takes priority. |
| Adaptive pace | After every two losses to damage, slow the next flight by 20 percentage points, down to 60%. Voluntary rewinds and timeouts do not count. A new sortie resets the pace. |
| High contrast | Outline hostile shots and strengthen danger markings. Available from pause in every flight mode. |

With slower speed, aim assist or adaptive pace enabled, campaign clears advance the story and save separate best flights. Grades, medals and standard bests stay unchanged. Replays run on the flight clock. Academy training, trials and challenges keep their own rules. High contrast alone keeps ordinary scoring.

### Flight Academy

The three lessons protect you from damage and save completion on this device. The simulator uses normal combat rules with unlimited retries. Training leaves campaign progress and records intact.

| Activity | What to do |
| --- | --- |
| Flight controls | Hold focused fire inside the ring for one second. |
| Record a wing | Hold the left relay for half a second, then rewind. |
| Link the relays | Choose **Save echo & link** and take the right wing. The lesson supplies an instructor echo if you have no saved lesson flight. |
| Watch demonstration | **Z** plays or pauses, **X** jumps to the next maneuver, **Left / Right** seek two seconds and **R** restarts. Press **Up** for the timeline, then **R** to take control. |
| Practice simulator | Pick any of the five bosses. **Left / Right** change difficulty. **X** cycles prepared and empty formations, plus a silent recording for Last Light. Pause to reset or switch encounters. |

## Start or resume the campaign

After Split Gate, **Continue** takes you to the furthest unlocked mission. After an ending, it becomes **Replay Last Light**. Choose **The Dawn Run** to see what happens next.

On the **Campaign** board, select an unlocked mission and press **Z** to open its flight plan, **X** to read the logs or **R** to review a saved best. Use **Left**, **Right** or **X** to switch between Kit and Mara in the logs.

On any campaign **flight plan**, including The Convoy, watch the maneuver and press **Z** to launch or **R** for a [shielded rehearsal](FLIGHT_ACADEMY.md#guided-flight). **Reduced motion** shows a still diagram. You can pause a rehearsal and choose **Flight plan** at any time. Each real sortie starts with empty echo slots.

Use **Left / Right** on a mission or flight plan to change difficulty. **Story** absorbs two hits per flight. One hit ends a flight on **Arcade** or **Ace**. Ace adds faster fire and flankers after the link. Move when the flankers lock on. Progress carries across difficulties, with separate best flights.

### Mission tips

Fire early so shots arrive as the relays open at 16 seconds.

| Mission | Flight plan |
| --- | --- |
| Split Gate | Record one wing and take the other. After the link, attack the center. |
| Blackout | Record the left wing through 18 seconds. Next time, wait in the middle. On the long light at 14 seconds, fly right across the dashed line. Only an echo can hold left and only the live pilot can hold right. |
| The Graveyard | Record left and right on separate flights. On the third pass, destroy the turret early and fire into the center while both echoes hold their wings. |
| Fracture | Fire down the middle for two seconds on each pass. Record over the left tracking node at 8 seconds. Take the right wing next time so the Hunter strikes the node. Leave marked rings within 1.5 seconds. If trackers remain, draw their aim and cross around 19 seconds. |
| Last Light | To silence a copy, stop firing during each 0.75-second scan while recording. Scans start at 4 seconds and repeat every 8 seconds. With a silent left echo, go right immediately. Otherwise dodge the red shots and head right around 14 seconds. |

The first three missions allow unlimited retries. On Arcade, Fracture gives you six rewinds and Last Light five. Story adds three to each limit and Ace subtracts one. Each relaunch costs one, even if you discard the recording. At zero, you can still win the current flight. **Restart sortie** restores the allowance and clears the formation.

### The Convoy

Either ending unlocks **Campaign → The Convoy**. Protect Kestrel, Marigold’s rescue launch, for a full minute. Aim under each marked lane and stop the raiders before they dive. Record one flank and cover the other as your echoes fade. Both ships must survive docking.

The rescue is a flashback with unlimited retries. Your ending changes Kit and Mara’s dialogue. Escort records favor remaining hull, then fewer echoes. The five boss grades, medals and challenge rotation stay unchanged. See the [escort plan and flight route](CONVOY.md).

### The Dawn Run

After either ending, choose **The Dawn Run** on the title screen or Campaign board. Use **Left / Right** to move and **Z** to interact. Before joining Mara on the bridge, you can visit Sol in the galley or use the arrow keys and **Z** to choose a drawing with Nell.

Press **Z** to start, then release it. Tap **Z** in each of the first two gold bands. In the third, hold **Z** until the bar fills. Your latest ending changes the rescue.

- **Destroy** — Aim at the gold panel with **Left / Right**. You can aim before starting or retrying. A miss keeps the flashes you’ve sent.
- **Share** — Record the port lamp, then press **Z** to start the starboard pass. Match your recorded flashes. A miss on starboard keeps the port recording.

The [epilogue](DAWN_RUN.md) allows unlimited retries and leaves your save untouched.

**X** skips a conversation. **Esc** pauses the episode. While paused, press **Z** to resume or **X** to leave. If you paused during the long signal, hold **Z** to pick it up again.

### Dodging wing fire

After the link, move your cockpit between the dashed orange lanes. The wing guns fire twin-tailed rounds along those paths. At half core health, the next attack cycle aims farther inward. Existing warnings stay accurate. Debris is harmless. See [boss patterns and timing](COMBAT.md).

### Story scenes

Kit and Mara react to events during campaign flights and retries. **Afterimage** plays when you first save a Split Gate echo in a session. **Porch light** uses your winning formation after a clear. In the gallery, it uses your best flight or a bundled recording. In Fracture, let Mara finish her question and retry within the sortie to unlock **Nine** and the rest of both logs.

Clear **Blackout** to unlock [**From both sides**](BLACKOUT.md). Watch your crossing from Kit’s cockpit and Marigold’s bridge, then see what the passengers did while the radio was out. **Story scenes** keeps your latest campaign win, even with assists or automatic scenes off. If the recording is missing, the gallery looks for a compatible best clear. **Sample flight** marks a demonstration when neither is available.

After Last Light, press **X** to ask Mara what she wants before choosing the drive’s fate. The conversation is optional and works with automatic scenes off. Either ending unlocks **What Mara wants** in **Story scenes**. Clear Last Light again to see the other ending. The gallery keeps the winning formation and history for each choice. See the [campaign notes](CAMPAIGN.md) and [Mara’s character plan](MARA.md).

Scenes advance automatically. **Z** or **Right** advances a line, **Left** repeats the previous line and **Esc** skips the scene. Switching windows pauses it.

In **Settings**, turn off **Story scenes** to skip automatic scenes and radio dialogue. For captions alone, leave scenes on and set **Voice** to **0%**. **Reduced motion** stills flybys, simplifies scenes and skips the victory camera move. You can also adjust shake, flashes and trails separately.

## The Captain’s Chair

Choose **The Captain’s Chair** on the title screen to play as Mara. Start with **Split Gate**, signal Kit through **Blackout**, then bring **Kestrel** home. Complete the **Fracture** flashback to unlock **Last Light**. Each watch lasts one minute of ship time. You can start on a fresh profile or return to a completed watch.

**Signal your own flight.** After a campaign win in Split Gate, Blackout, The Convoy or Fracture, look for **Your flight** on the corresponding watch. You’ll see your fighter, echoes and the attacks you faced through Marigold’s windows. Use **Left / Right** on the list to switch between the recording and **Standard**. Press **Z** to start.

- **Left / Right** route power. One circuit charges while the others drain. Keep all three above zero.
- **Z** issues the displayed order. Select its circuit and charge it above the listed cost before the deadline. Missing three routine orders or one critical order ends the watch.
- **X** operates the bow lamp. In Blackout, tap on each short mark, then hold on the third before Kit crosses. Keep holding until you see **Signal sent**.
- On a recorded Split Gate or Kestrel watch, tap **X** when prompted to mark the gap, warn the deck or flash thanks. These optional signals change what the crew says afterward. You can still earn all three stars if you miss one.
- **Up / Down** and **Z** choose Sol’s assignment while the clock is stopped. **Esc** pauses during a watch.

In Kestrel, confirm the approach and the catch when the moving diamond is between the brackets. Sending Sol to the winch widens both windows. See the [bridge guide and implementation plan](CAPTAINS_CHAIR.md) for timing, scores and retries. The watches leave Kit’s campaign and flight records alone.

**Fracture — Before You Ask.** Press **X** during one of the first three charging rings to plot a safe course. When Sol asks what Kit should hear, choose Mara’s mic or the galley and confirm the matching order. Mara’s [private conversation with Sol](CAPTAINS_CHAIR.md#fracture--before-you-ask) depends on whether Kit answered her question on this pass. To revisit an unlocked **Nine** with an older save, choose **Standard** with **Story scenes** on.

**Last Light — The Weight of Memory.** On the watch list, use **Left / Right** to select an earned campaign ending or **Standard**. Tap **X** once when **Close shutters** appears. A quiet scan needs no action. At 28 seconds, decide where Sol will take the helm. Complete the [handover](CAPTAINS_CHAIR.md#last-light--the-weight-of-memory) and stay for the conversation. Standard stops before Kit decides. To hear Sol’s recollection on **The Dawn Run**, finish the watch for your latest campaign ending and visit the galley.

## Echo Trials

Select **Echo Trials** from the title screen. Use the arrows to choose any of [12 tactical puzzles](TRIALS.md), **X** for a hint and **Z** to fly. Watch the countdowns and keep every target in a wave lit together. Hold **R** to end a recording, then save it to fly alongside it. On limited ammunition, each ship gets its own supply.

Earn bronze for a clear, silver for meeting one extra goal and gold for both. Press **R** on the board for your best solution or on the result for your latest attempt. **Esc** from the result returns to the board and clears the formation. Trials have unlimited retries and separate medals.

## Replay and tactical planning

**Practice this moment.** When this shortcut appears on a campaign retry screen, press **Right**. The game pauses a copy of your flight just before a maneuver you can change. Choose **Speed** or **Guidance** to adjust the exercise, then **Start practice**. Press **R** to try again from the same spot. Press **Esc** on the result or choose **Return to retry** from pause to get back to the original flight and highlighted choice. [How practice picks a moment](TACTICS.md#practice-this-moment).

**Try a different dodge.** Press **R** after a loss to watch the last three seconds at half speed. Press **X** for the timeline, step back through events with **Left**, then press **R** to take control. Your original result and retry selection stay intact.

After a campaign win, choose **Review flight**. Press **R** on simulator or challenge results to review that flight. Survival replays cover the final sector. Replays are silent and start paused with **Reduced motion**.

| View | Controls |
| --- | --- |
| Replay | **Z** plays or pauses. Tap **Left / Right** for one tick, hold to scrub or drag the time bar. **Up / Down** isolate ships. |
| Timeline | **Left / Right** jump between events. Click triangles for threats, diamonds for damage or outcomes, and circles for relays or echoes. Use **Up / Down** and **Z** to select a tool or speed. |
| Takeover | **R** restarts practice at the takeover point. **Esc** pauses and lets you return to the recording. On a final frame, practice starts one tick earlier. |
| Squadron paths | **Z** plays or pauses. **Up / Down** isolate ships. Gold bars mark relay holds of at least half a second. **X** cycles normal, half and quarter speed. |
| Compare clears | Both flights share a clock. **Z** plays or pauses, **Left / Right** scrub, **X** changes speed and **Up / Down** switch alternatives. The shorter flight holds its final frame. |

**Plan a retry.** Highlight a save, discard or replacement, then press **X** and **R**. The preview plots the proposed echoes and their shots. Tracers ignore collisions, so actual hits may differ. Open **Squadron paths** from a replay timeline to see the pilot too.

**Compare strategies.** Choose **Compare clears** on a winning flight’s timeline. The game requires distinct clears with matching mission, difficulty, rules and seed. It keeps one alternate campaign clear beside the best and up to two compatible practice clears in memory. Takeovers leave scores, saves, spares and playtest reports unchanged. See [replay details](TACTICS.md).

## Challenges and pilot progression

All **Challenges** are available immediately. **Left / Right** set difficulty independently of the campaign. **Esc** pauses the run. Daily, Boss rush and Survival disable Rewind. Restarting or leaving forfeits those attempts.

| Mode | Record | Finish unlocked |
| --- | --- | --- |
| Daily challenge | Fastest clear meeting the displayed time, link or squadron kill goal. The local date at launch determines the challenge, even across midnight. | Daybreak |
| Boss rush | Fastest five-boss run. Failed attempts count. Spend a spare to retry the current boss. Story gives two, Arcade one and Ace none. | Crownfire |
| Survival | Longest time, then most squadron kills. Each completed minute adds an echo, up to three. Position and remaining shields carry over. Defeat records the result. | Aurora at 60 seconds or more |
| Elite encounters | Fastest clear for each boss and difficulty. Fewer echoes break ties. Unlimited retries. | None |

### Elite encounters

Open **Challenges → Elite encounters**. Pick any boss with **Up / Down**. **X** switches between prepared wings and starting empty. Press **Z** to launch. Link the relays, destroy the turret and finish the core by 60 seconds. Reinforcements arrive after the link and at half core health.

- Shoot the blue shield carrier beside its barrier to reopen the firing lane.
- Destroy the gold mine layer before it drops its payload. You can still shoot a mine before the blast or move clear of the ring.
- Pink interceptors aim ahead of an echo. If no echo is flying, they mark your current position. Dodge away from both lines after they lock.

Hold **R** to end a flight and change your formation. Tap **R** on a result to review the attempt or in the briefing to watch your best. See [Elite tactics and timing](ELITE.md).

### Pilot record and hangar

Boss grades rise from **D** through **C**, **B**, **A** and **S**. Earn one step each for clearing by 35 seconds, clearing by 28 seconds, linking by 17.5 seconds and using the minimum formation. Both time marks can count. The formation mark requires two echoes in The Graveyard and one against each other boss.

**Precision** rewards a link by 17 seconds. **Efficiency** requires a clear by 30 seconds with the minimum formation. **Ingenuity** varies by mission. Each mission medal counts once toward your title across difficulties. See [requirements and ranks](CHALLENGES.md).

- **Challenges → Pilot record** shows grades, medals and times. **Z** reviews a saved flight. **X** toggles the amber personal best ghost. A matching campaign, Daily or Elite ghost shows your previous route without firing, taking hits or using an echo slot.
- **Challenges → Hangar** previews all five finishes. **Z** equips an unlocked finish. Your first medal unlocks Northstar. Finishes are cosmetic.

## Run a local playtest

For a captions-only test of either ending, use the [Dawn Run playtest guide](DAWN_RUN.md#first-time-player-test). These sessions use a temporary profile and produce no report.

Use the [host guide](PLAYTEST.md) and [matching handout](PLAYTESTER.txt). For the [Beta 2 study](BETA2_STUDY.md), use the archived handout. With consent, choose **Flight Academy → Playtests → Start guest session**. The guest gets default controls and a fresh profile. **End playtest** offers one optional question. **Finish session** deletes temporary saves, restores your profile and opens the report.

Under **View reports**, use **Left / Right** for sessions and **Up / Down** for difficulty. Reports contain Academy use and campaign and simulator summaries. Abandoned flights count as incomplete. Reports exclude names, raw controls and recordings. See the [five-pilot study](FLIGHT_ACADEMY.md).

## Local diagnostics

Choose **Settings → Diagnostics → Start diagnostics** from the title or pause menu. This is off at launch and unavailable to guests. **Stop & save**, quitting or starting a guest session saves aggregate flight frame times, including frames longer than 50 ms, plus the game version and OS family.

An unhandled Python error during recording saves those totals with the error category and game module line numbers. Startup errors, system crashes and forced quits may leave no report. No messages, local paths, inputs or saves are included. Nothing is uploaded. Review each file before sharing it privately or delete it in the pilot folder.

## Saved data

| System | Pilot folder |
| --- | --- |
| macOS | `~/Library/Application Support/Starfighter Echo/` |
| Windows | `%LOCALAPPDATA%\Starfighter Echo` (defaults to `%USERPROFILE%\AppData\Local\Starfighter Echo`) |
| Linux | `$XDG_DATA_HOME/starfighter-echo/` (defaults to `~/.local/share/starfighter-echo/`) |

On Windows and Linux, an older version may have saved everything under
`Library/Application Support/Starfighter Echo` in your home folder. If the
native folder is missing, the game copies the old profile on launch and
keeps the original. If copying fails, the game keeps using the old folder
and retries next time. An existing native folder takes priority. To restore
a backup, close the game, back up your current pilot folder and replace it
with the saved copy.

| File | Contents |
| --- | --- |
| `campaign.json` | Mission progress, story choices and campaign history |
| `bridge.json` | Best stars for each watch and Sol’s latest successful Last Light assignment per ending |
| `settings.json` | Controls, difficulty, accessibility, audio and lesson completion |
| `pilot.json` | Grades, medals, records, equipped finish and ghost preference |
| `*.gz` | Campaign bests, alternate clears, dated Daily bests, story memories and archived recordings |
| `trials/` | Best Echo Trials solutions, including the recordings that earned each medal |
| `elite/` | Elite bests and alternate clears by boss and difficulty |
| `assisted/` | Assisted campaign bests and alternate clears |
| `playtests/` | Numbered guest reports. Move a report to the Trash to remove it. |
| `diagnostics/` | Latest opt-in `performance.json` and `crash.json`, each replaced independently. |

Boss records favor faster clears, then fewer echoes. Earlier recordings play under their original rules. See [combat compatibility](COMBAT.md#replay-compatibility).

## Development

From the repository root, use uv to run the game with Python 3.13 in
PowerShell or a POSIX shell. The first run needs network access to fetch
missing dependencies.

```sh
uv run --locked --no-dev --python 3.13 python run.py
```

For development, install the locked tools before using `--no-sync`.
These commands build for the operating system and CPU running Python.

```sh
uv sync --locked --python 3.13 --group art
uv run --no-sync ruff check echo tests run.py package_game.py tools
uv run --no-sync mypy echo tests run.py package_game.py tools
uv run --no-sync python -m coverage run --branch --source=echo -m pytest -q
uv run --no-sync python -m coverage report --show-missing
uv run --no-sync python package_game.py
```

If you have Make, these shortcuts use the same environment.

| Command | Result |
| --- | --- |
| `make install-dev` | Install the locked environment, including the art tools. |
| `make play` | Run from source. |
| `make check` | Run Ruff, strict mypy and pytest. |
| `make build` | Run the checks, build the game, verify the archive and leave both in `dist/`. |

[GitHub Actions](.github/workflows/ci.yml) checks both Mac architectures, Windows and
Ubuntu on pull requests and pushes to `main`. Each job runs the source
game and a fresh extraction with a temporary pilot, simulated display
and audio. A keyboard check records a wing, voluntarily rewinds, saves
the echo, wins Split Gate and reloads the campaign and replay. CI also
checks the launch guide and every bundled asset, runs the suite with branch
coverage and uploads the verified archive. See the [desktop plan and
manual checks](PLATFORMS.md) and the [beta release and signing plan](RELEASE.md).

The [original concept](IDEA.md) explains the time loop. [Art notes](ART.md) cover model rendering and image prompts. The [fonts folder](echo/assets/fonts/) includes licenses for Barlow, Tomorrow and IBM Plex Mono.

Sound generated the voices, music and effects. Each line in the [script](echo/dialogue.py) has a matching mono FLAC in `echo/assets/voices/`. The [audio mixer](echo/sound.py) plays 13 chapter scores and four synchronized 60-second flight parts. Each echo’s part fades with its ship. The Captain’s Chair uses the pilot’s part. Mara’s campaign cutaways, **From both sides** and **What Mara wants** play without music.

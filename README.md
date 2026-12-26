# Starfighter Echo

**On an Apple Silicon Mac, double-click Starfighter Echo.app in Finder.** It includes the game, Python, pygame-ce, art and sound. You can move it anywhere and play offline with just the keyboard. If you cloned this repository, follow [Development](#development) to run from source or build the app.

## Learn to fly

Choose **Flight Academy** on the title screen or press **X** on the Split Gate flight plan. Use the arrows to navigate, **Z** to select and **Esc** to go back. If you remap controls, follow the labels on screen.

| Activity | What to try |
| --- | --- |
| Flight controls | Move the white cockpit diamond into the ring. Hold Focus and fire together for one second. |
| Record a wing | Fire under the left relay as it opens at 16 seconds. Hold **R** to rewind once the recording can hold the relay. |
| Link the relays | Choose **Save echo & link** to fly alongside your own recording. Hold the right relay while the echo holds the left. Starting this lesson directly provides an instructor recording if you haven't saved one this session. |
| Watch demonstration | Follow both flights from the first shot to the exposed core. **X** pauses at the next maneuver, **Z** plays or pauses, **Left / Right** seek two seconds and **R** returns to the start. Press **Up** for the current flight's timeline, then **R** to take control. |
| Practice simulator | Pick any of the five encounters, including missions you haven't reached yet. Change difficulty with **Left / Right** and formation with **X**. Use prepared recordings or start empty. Last Light also offers a silent recording. Pause to reset the starting formation or change encounters. |

Lessons shield you from damage and remember completion on this Mac. Practice uses the selected combat rules with unlimited retries. Training does not change campaign unlocks, best flights, story memories or rewind counts.

**After a flight ends**, press **X** on the retry screen for **Flight analysis**. Inspect the last frame, incoming threat, shots fired, hits and best relay overlap. The next-flight advice follows the highlighted save, discard or replacement action. **Esc** returns to that selection. Repeating the same mistake can trigger an extra tip. Toggle **Settings → Adaptive hints** to control those tips independently of warnings and radio captions.

## Replay and tactical planning

**Try a different dodge.** Press **R** on the retry screen to replay the last three seconds at half speed. The final frame marks the cockpit and names the threat. Press **X** to open the timeline, **Left** to jump to an earlier event, then **R** to take control. The original flight and your selected retry action stay intact.

| View | Default controls |
| --- | --- |
| Replay | **Z** plays or pauses. Tap **Left / Right** to step one simulation tick, or hold to scrub. **Up / Down** isolate ships. **X** opens the timeline. **R** takes control. |
| Timeline | **Left / Right** jump between events. Triangles mark threats, diamonds mark damage and circles mark relay or echo events. Click a marker to jump directly to it. Use **Up / Down** and **Z** to play, change speed, plot routes, compare clears or take control. |
| Takeover | Fly normally. **R** retries from the same moment. **Esc** pauses and lets you return to the replay. Selecting the final frame starts practice one tick before the outcome. |
| Squadron paths | **Z** plays or pauses the combined routes. **Up / Down** isolate a pilot or recording. Gold intervals mark relay coverage. **X** cycles normal, half and quarter speed. |
| Compare clears | Both sides use the same clock. **Z** plays or pauses, **Left / Right** scrub, **X** changes speed and **Up / Down** cycle available alternatives. The faster flight holds its final frame. |

Press **Esc** to go back. You can also drag the bottom time bar. Replays are silent and open paused with **Reduced motion**. Live takeovers keep the engine and combat sounds. A takeover cannot spend rewinds or spares, unlock rewards, change your story, replace an echo or write a guest attempt. Survival reviews cover the final sector and practice ends at its boundary.

**Plan the next formation.** Highlight a save, discard or replacement on the retry screen. Press **X** for analysis, then **R** to see the proposed lineup before committing. Inspect where each recording fires and fades. Preview tracers ignore collisions, so an escort can still intercept a shot on the next flight. A completed replay uses relay hits accepted during that battle.

**Compare two strategies.** After a win, open **Review flight → X → Compare clears**. Campaign saves keep one distinct alternate clear beside each best (`.alternate.gz`). A faster clear moves the former best to this slot. You can also win a takeover or press **R** after a simulator clear to compare practice flights. Up to two distinct practice clears for the latest encounter stay in memory during the profile session. Comparisons require the same mission, difficulty, rules and seed. See the [implementation plan and checks](TACTICS.md).

## Run a local playtest

Choose **Flight Academy → Playtests → Start guest session** with the participant's consent. The guest starts with default controls, Arcade difficulty and a fresh campaign. The title screen shows when reporting is active. Choose **End playtest → Finish session** to restore the usual profile and open the report. The guest's temporary saves are removed at session end. Closing the game during a flight records an incomplete attempt.

**View reports** opens previous sessions. Switch reports with **Left / Right** and difficulties with **Up / Down**. Split Gate milestones count campaign launches on that difficulty. Practice clears and launches are shown separately. Normal play creates no playtest report.

Reports stay in `~/Library/Application Support/Starfighter Echo/playtests/`. Each numbered JSON file contains training use and flight summaries. It excludes raw inputs, recordings and player names. To remove a report, move its file to the Trash in Finder. See the [Academy plan and five-pilot observation sheet](FLIGHT_ACADEMY.md) for the uncoached study.

## Challenges and pilot progression

Choose **Challenges** on the title screen. Use **Up / Down** to pick a mode, **Left / Right** to select Story, Arcade or Ace, and **Z** to launch. All three modes are available immediately. Challenge difficulty is independent of campaign difficulty. **Esc** pauses the clock and lets you restart or leave. Rewind is disabled.

| Mode | How to set a record | Finish earned |
| --- | --- | --- |
| Daily challenge | Defeat the boss with the supplied echoes and meet the displayed time, link or squadron kill target in the same flight. Fastest qualifying clear wins. Retry as often as you like. | Daybreak |
| Boss rush | Clear all five bosses in sequence with prepared echoes. Story gives two spare ships, Arcade one and Ace none. Using a spare retries the current boss. Failed flights count toward your time. | Crownfire |
| Survival | Dodge escalating waves. Every minute, your last flight joins you as an armed echo. Keep up to three. Position and remaining shields carry forward. Longest time wins, with squadron kills breaking ties. | Aurora after one minute |

The daily rotation uses this Mac’s local calendar date. A flight in progress stays on its launch date across midnight. Survival results are recorded when your ship is lost. Leaving or restarting a run early forfeits the attempt.

### Pilot record and hangar

Each campaign clear starts at **D**. Move up one grade for each target met, through **C**, **B**, **A** and **S**. Clear by 35 seconds, clear by 28 seconds, link by 17.5 seconds and fly with the minimum formation. The Graveyard needs two echoes. The other missions need one. You can earn both time marks on one clear.

Earn **Precision** for linking by 17 seconds and **Efficiency** for clearing within 30 seconds with the minimum formation. **Ingenuity** rewards a different echo tactic in each mission. See **Challenges → Pilot record** for the exact requirements. Your highest grade, fastest time and earned medals are kept independently on each difficulty. Each distinct mission medal counts once toward your title across all difficulties. Start as a Cadet and advance to Pilot at 3, Flight Leader at 6, Squadron Leader at 10 and Ace at all 15.

Press **X** in **Pilot record** to toggle the optional amber **PB** ghost. Press **Z** on a mission with a saved replay to review it. A matching campaign or daily best can fly alongside you and appear in the post-flight review. You can also toggle it from Pause. The ghost cannot fire, take a hit, draw enemy fire or fill an echo slot.

Open **Challenges → Hangar** to preview all five finishes and press **Z** to equip one. Your first campaign medal unlocks **Northstar**. All finishes use the same flight and combat rules.

Progress and preferences live in `~/Library/Application Support/Starfighter Echo/pilot.json`. Daily best recordings use separate dated files. Opening Challenges credits compatible campaign bests already on this Mac. Challenge runs leave campaign saves, story choices and Academy reports alone. Guest records disappear when the session ends. See the [implementation plan and verification notes](CHALLENGES.md).

## Start or resume the campaign

Mara is flying the last ferry out of Lumen with 86 people aboard. You play her brother Kit. Every time the Echo drive rewinds a minute, you remember the previous flights. Mara only knows what she's seen on this pass. Beyond the gate, something else starts remembering too.

Press **Z** on the title screen to launch Split Gate. After your first clear, **Continue** names your furthest unlocked mission and **Replay Split Gate** takes you back to the beginning. To pick a mission or difficulty, press **Down** once and **Z** to open **Campaign**. Press **Z** to start the selected mission, then **Z** on the flight plan to fly.

- Use **Up / Down** to revisit a mission. Press **X** for Kit's private log or **R** to watch your best flight for the selected difficulty. **Esc** goes back.
- Use **Left / Right** on the board or flight plan to change difficulty. **Story** absorbs two hits per flight. **Arcade** keeps the original one-hit rule. **Ace** adds faster fire and flankers after the link. When they lock on, release Focus and cross lanes or tap Up if you're in the middle. Each difficulty has its own best flights. Unlocks carry across all three.
- **Next mission** is selected after your first clear of each stage. **Review flight** is next to it. Leaving a sortie clears the active recordings. Completed missions, discovered endings, best flights and settings persist. An existing Arcade clear of Split Gate unlocks Blackout.

### Story scenes

**Last ferry** opens Split Gate. **Afterimage** plays the first time you save an echo there each session. Mara's plan depends on your recording. **Porch light** uses the paths and timings of your winning flight. The story gallery uses a personal best or a bundled clear to replay that scene.

Four more animated briefings follow Kit and Mara along the escape route. **Stolen coordinates** plays back a recording you used to clear The Graveyard. Listen to Mara during Fracture. If she finishes her question, retrying the flight unlocks **Nine** and the rest of Kit's log.

After Last Light you decide what happens to the drive, even with automatic scenes disabled. Clear it again to make a different decision. **Story scenes** keeps the most recent winning formation for each ending, along with separate counts for deliberate rewinds and ships lost. Both choices are always available.

Kit and Mara speak in 11 scenes, during combat and on the retry screen. Radio calls react to events in flight. Captions stay on screen while music and effects dip under the dialogue. Set **Settings → Voice** to adjust speech independently or choose **0%** for captions alone. All dialogue is bundled for offline play.

Scenes advance automatically. Use **Z** or **Right** for the next line, **Left** to hear the previous line again and **Esc** to skip a scene. Switching to another window pauses the scene and audio. In **Settings**, enable **Reduced motion** for still shots or turn **Story scenes** off to skip all automatic scenes and radio dialogue.

### Flight controls

| Key | In flight |
| --- | --- |
| Arrows | Move. Only the white cockpit diamond can take a hit. |
| Z | Hold to fire. With **Settings → Auto fire** enabled, hold Z to stop firing and release to resume. |
| X | Hold to move slowly and tighten your shots. Release to cross at full speed. |
| R | Hold for 0.6 seconds to end this recording. Release early to cancel. |
| Esc | Pause, see controls, change settings or leave the sortie. |

### Your first two flights

**First flight.** Hold Z and fly left until you are under the relay. Hold X once lined up. Keep firing when the clock reaches **16 seconds**. Around 18 seconds, hold R, then choose **Save echo & fly**. A destroyed ship can become an echo too.

**Next flight.** The gold marks on an echo's bar show when it hit a relay. An **L** or **R** means it can hold that wing for the required half second, including shots still in flight when it disappears. Take the opposite wing. Hit both relays together for half a second, then shoot the center core until it breaks. Stay alive and finish before 60 seconds. Each echo repeats its own flight and shots. It disappears at the original endpoint even if you prevent the attack that killed it. It cannot intercept enemy fire. If all three slots are full, choose an echo to replace or discard your latest flight.

**After a clear.** Choose **Review flight** for [replay and tactical planning](#replay-and-tactical-planning). Your fastest clear is saved automatically, with fewer echoes breaking ties. Saves live in `~/Library/Application Support/Starfighter Echo/`.

**Settings** lets you adjust the mix, shake, flashes, trails and reduced motion. Choose **Remap controls**, pick the keyboard or controller column, select an action and press its new binding. Conflicting bindings swap. SDL joysticks and controllers are optional. By default, use the stick or D-pad, the first three buttons and Start (button 8 on unmapped sticks).

### Mission tips

Every sortie starts with a fresh squadron. Release X when crossing between lanes to move at full speed. The clock counts up. Fire before you reach 16 seconds so your shots arrive as the switches open.

| Mission | Flight plan |
| --- | --- |
| Split Gate | Record one wing and take the other yourself. Once linked, move to the center and focus fire through the turret into the core. |
| Blackout | Only an echo can hold left. Record it through 18 seconds. Start the next pass in the middle. Watch for two short flashes. On the long light at 14 seconds, release Focus and fly right. Only your live ship can cross and hold right. The radio returns on the link. |
| The Graveyard | Fire from launch through 18 seconds on the left, then do the same on the right. Check the overlap on the retry screen. Shoot down the middle on the third pass to destroy the turret and complete the link. |
| Fracture | Fire down the middle for two seconds on each pass. Record over the left tracking node at 8 seconds. Fly right next time so the hunter strikes the node and disables a tracker wave. If you miss the node, draw the trackers' aim and cross at about 19 seconds. Leave any marked ring within 1.5 seconds. |
| Last Light | Record the left wing. Stop firing during the scans at 4.00–4.75 and 12.00–12.75 seconds to leave a silent copy, then take the right wing immediately on the next pass. If you fired through the scans, dodge the marked lanes until the red shots pass. Aim for the right wing at 14 seconds. |

The first three missions allow unlimited rewinds. On Arcade, Fracture allows six and Last Light allows five. Story adds three to each limit and Ace subtracts one. Relaunching costs a rewind even if you discard the flight. At zero you can still win on the current flight. If a link is impossible, press **Esc** and choose **Restart sortie** to restore the full allowance and empty the echo slots.

### Dodging wing fire

Watch for dashed orange lines after the link. Each arrow marks a firing lane near your altitude. Move your white cockpit diamond into a gap before the twin-tailed rounds arrive. The Carrier fires in parallel, the Jammer pulses twice, the Vault fans outward, the Hunter angles inward and the Beacon fires from the outside in. At half core health the armor breaks away. The next volley aims closer to the center. A lane that's already marked stays put.

**Reduced motion** stills the flybys and skips the victory camera move. The firing paths, countdown and cockpit markers stay visible. Flying debris is harmless.

## Development

The included app runs on its own. For source changes, use Python 3.13, uv and Make.

- `make install-dev` installs the locked project environment.
- `make play` starts the game from source.
- `make check` runs Ruff, strict mypy and pytest, including all 15 mission and difficulty combinations, keyboard navigation, both endings, challenge runs and every daily objective across the tested seeds.
- `make build` runs the checks, builds `dist/Starfighter Echo.app`, verifies its local signature and tests the campaign menu, opening, launch, firing, first Academy lesson, daily challenge, replay timeline and takeover with a temporary profile. The local build is ad-hoc signed and has no Apple notarization.

The simulation in `echo/sim.py` advances at 120 ticks per second. Replay files pair the winning inputs with independent echo poses and volleys, the mission version and seed. Replays play silently so they can be scrubbed in either direction. The chapter menu's sample recording, `echo/assets/story/approach.gz`, uses this same format. It contains a clear with three echoes lasting 18, 20 and 7 seconds.

The [combat overhaul](COMBAT.md) introduces version 3 encounters. Earlier recordings play under their original rules. Campaign, Daily and Boss rush start fresh time comparisons, and only matching flights can appear as ghosts. Replacing a previous campaign or daily recording backs it up with a `.v1.gz` or `.v2.gz` suffix. Grades, medals, unlocks and Survival records carry over.

[Art notes](ART.md) cover the fleet renderers and the prompts for the backgrounds and portraits. Run `.venv/bin/python tools/cinema_models.py` and `.venv/bin/python tools/model_icon.py` to re-render the cinematic models and icon. The animated sequences in `echo/cinema.py` and `echo/films.py` follow the dialogue and audio clock in `echo/story.py`. See the [campaign plan and verification notes](CAMPAIGN.md) for the scope and playtest protocol.

Each chapter has its own instrumental cue. The flight score uses four synchronized 60-second parts at 120 BPM. Each echo's part drops out when it fades. The voices, music and effects were generated with Sound. Each script entry in `echo/dialogue.py` matches a mono FLAC recording in `echo/assets/voices`. The voice takes were edited for timing, tone and level. The font licenses for Barlow, Tomorrow and IBM Plex Mono are in `echo/assets/fonts`.

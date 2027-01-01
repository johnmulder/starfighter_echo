# The Dawn Run and cinematic overhaul

## Playable goal

Three months after Lumen, Marigold is boarding for her first scheduled dawn
run. Kit is a passenger. Before departure he can visit the galley, find his
window seat and catch up with Mara on the bridge. A mailboat loses its guide
in the glare of sunrise. Help it dock, read the letter it brings, and give
Kit a chance to sleep for the journey.

The Convoy remains a flashback. The Dawn Run follows the latest campaign
ending, even if the player rescued Kestrel or last played a bridge watch
under a different one. If Sol took the helm in [Last Light](WEIGHT_OF_MEMORY.md)
for this ending, she tells Kit about it in the galley. Her story depends
on where she steered from. The rescue still follows Kit’s choice.

## Implementation order and acceptance criteria

1. **A small, playable rescue.** Build a deterministic lamp exercise at the
   flight clock rate. Teach with visible timing marks and a safe retry.
   After Destroy, steer a single beam across three bearings. After Share,
   capture a port signal, then light starboard in time with the recorded
   flashes. Keep the first pass on a miss. No weapon fire, permanent losses,
   or rewind charges. Test early, late, held and repeated input.
2. **A ferry worth visiting.** Stage a galley, a forward bridge and a window
   seat. Layer near and far movement, practical instruments, steam, reflections
   and a visible mailboat approach. Draw the success state before the cut
   back to the cabin. Keep a readable still composition with motion reduced.
3. **Acting and sound.** Carry over Kit, Mara and Sol’s voices. Give the
   porch signal, the orange soda and the coffee a purpose in the action.
   Time speech, pauses, blinks, expressions and listening shots from the
   performance. Frame the person receiving the news as well as the speaker.
   Use cabin ambience and individual lamp sounds. Dialogue stays legible
   without sound and unheard lines never gate the rescue.
4. **Connect the episode.** Offer The Dawn Run after either ending. Use the
   most recent Last Light choice and its saved memories. Allow replay
   without changing the choice, awards, best flights or guest profile.
   Support remapped controls, pausing, focus loss, skipping conversations
   and reduced motion. Check both paths on the keyboard from existing saves.
5. **Apply the cinematic work to the campaign.** Start with intimate scenes
   where an expression carries the line. Keep existing scores, sync points,
   measured silences, subtitles, skips and gallery replay. Review full speed,
   paused and reduced-motion frames. Expand cockpit blocking, hand gestures
   and reaction shots across the other chapters after checking this treatment.
6. **Review and ship in increments.** Run focused tests with each commit,
   then the full repository checks, build and smoke test. Inspect the actual
   rendered shots and listen through handoffs. Check packaged assets offline.

## Aboard Marigold

Both paths open from the title screen and Campaign board after Last Light.
See the [keyboard guide](README.md#the-dawn-run). Boarding never writes a
save. The letter uses the losses and remembered question stored with the
ending, falling back to campaign totals on older saves. Visiting Nell changes
the illustration and the moment when Kit reads the names.

The [cast](DAWN_ART.md) has six poses each. The game samples voice levels
12 times per second to choose among three mouth shapes. Listeners have
their own reaction shots. Reduced motion holds a still expression. The
43 recorded lines and cabin ambience play offline.

## Campaign scenes

*Blackout* follows Sol and Mara on the bridge during the power transfer.
In *What Mara wants*, the camera stays on Mara as Kit answers. All
gallery previews hold still with reduced motion.

| Campaign scene | Performance |
| --- | --- |
| Last ferry, Afterimage | Meet Kit behind the visor. After his first death, catch him checking that he’s still alive. |
| Porch light | Kit listens to Mara, reaches for the switch and answers with the wing light. Cut outside on the first flash. |
| Blackout | Sol throws the switch during Mara’s pause. Cabin power drops as the bow lights up. |
| From both sides | Watch Kit cross in Mara’s light, then see the passengers’ windows come alive. |
| The Graveyard, Fracture, Last Light | Cut between Kit’s reactions and the flight demonstrations. |
| Stolen coordinates | Follow Kit’s response to the recording, then show Mara recognizing the scratches on his ship. |
| Nine | Mara raises her mic after calling Sol. The indicator follows the boom. |
| What Mara wants | Her fingers tighten around the lever and release. Stay with her for the end of Kit’s reply. |
| What comes next | Mara offers to listen, then the camera finds Kit’s seat. |
| The other seat | Mara sets a condition for sharing the drive. The display shows both signals. |
| The crossing, Twelve aboard | Kit’s hand shakes before the flashback and steadies for the answering light. |

## Verification

- Keyboard tests start at the menu, finish each rescue, and compare the
  campaign file byte for byte. They cover remapping, focus loss during
  a hold, early release, retries, caption timing and both drawing choices.
- Lamp tests run at 30, 60 and 120 frames per second. A recorded signal
  only moves the mailboat when the player matches it on starboard.
- Scene tests check the count of 86, the switch and bow light, and whose
  mouth moves during a reply. They cover seeking, reduced motion and
  all five signal sequences with sound and flashes disabled.
- The desktop smoke test enters Kit’s cockpit, boards with a temporary
  completed profile and visits Sol to load all four character sheets.

The captions-only keyboard walkthrough led to four changes. The menu
identifies Last Light as a replay, the lamp can be aimed before starting,
early and off-target presses get immediate feedback, and the long flash
shows when to keep holding. On Share, the second pass follows the actual
port timing and preserves that recording through repeated misses.

## First-time player test

Human observations are still pending. Run each command separately from
the project folder, alternating which route players see first.

```sh
uv run --locked --python 3.13 python run.py --dawn-playtest destroy
uv run --locked --python 3.13 python run.py --dawn-playtest share
```

For a standalone build, run the launcher from its extracted folder with
the same `--dawn-playtest` option.

| System | Launcher |
| --- | --- |
| macOS | `"./Starfighter Echo.app/Contents/MacOS/Starfighter Echo"` |
| Windows PowerShell | `& ".\Starfighter Echo.exe"` |
| Linux | `"./Starfighter Echo"` |

Each session starts at the title with default keys, story on, audio muted
and one ending unlocked. Quit the game between routes. Normal exit removes
the temporary profile. The launcher leaves the owner’s saves alone and
creates no playtest report.

Ask the player to board Marigold for her first morning run. Let them
find the ferry and work out the controls unaided. Note the first cue
they follow, the first miss, how they recover and any help they request.
After both runs, ask what changed and why. Record the route order along
with these observations.

### Questions for the observer

- Can players find the ferry and finish both rescues without help?
- Can a player tell why the other lamp works differently after Share?
- Do the passenger encounters make the rescue feel personal?
- Where does a reaction need a longer hold, a closer shot or silence?
- Can someone following captions alone read every cue and recover from a miss?

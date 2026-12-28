# The Dawn Run and cinematic overhaul

## Playable goal

Three months after Lumen, Marigold is boarding for her first scheduled dawn
run. Kit is a passenger. Before departure he can visit the galley, find his
window seat and catch up with Mara on the bridge. A mailboat loses its guide
in the glare of sunrise. Help it dock, read the letter it brings, and give
Kit a chance to sleep for the journey.

The Convoy remains a flashback. The Dawn Run follows the latest ending,
even if the player rescued Kestrel under a different one.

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

## First playable version

Both paths open from the title screen and Campaign board after Last Light.
See the [keyboard guide](README.md#the-dawn-run). Boarding never writes a
save. The letter uses the losses and remembered question stored with the
ending, falling back to campaign totals on older saves. Visiting Nell changes
the illustration and the moment when Kit reads the names.

The [cast](DAWN_ART.md) has six poses each. The game samples voice levels
12 times per second to choose among three mouth shapes. Listeners have
their own reaction shots. Reduced motion holds a still expression. The
37 recorded lines and cabin ambience play offline.

| Campaign scene | First cinematic pass |
| --- | --- |
| Porch light | Mara puts in for the dawn run as the route lights up. |
| Stolen coordinates | Cut from the scratches to Mara recognizing Kit’s ship. |
| Nine | Mara raises her mic after calling Sol. The indicator follows the boom. |
| What Mara wants | Her fingers tighten around the lever and release. Stay with her for the end of Kit’s reply. |
| What comes next | Mara offers to listen, then the camera finds Kit’s seat. |
| The other seat | Mara sets a condition for sharing the drive. The display shows both signals. |

## Verification

- Keyboard tests start at the menu, finish each rescue, and compare the
  campaign file byte for byte. They cover remapping, focus loss during
  a hold, early release, retries, caption timing and both drawing choices.
- Lamp tests run at 30, 60 and 120 frames per second. A recorded signal
  only moves the mailboat when the player matches it on starboard.
- The bridge tests check that the count reaches 86, Mara releases the
  lever and Kit’s reply cannot animate her mouth. Seeking and reduced
  motion are checked separately.
- The Mac smoke test boards with a temporary completed profile and visits
  Sol to load all three character sheets. First-time player observations
  are still outstanding.

## Next cinematic pass

1. Watch first-time players attempt both lamp routes with captions alone.
   Note where they first look for the timing cue and how they interpret
   the second pass. Revisit the instructions if they need coaching.
2. Stage Kit’s helmeted reactions in the cockpit. Start with the silence
   before the answering light and the recorder playback. Keep the visor,
   light direction and controls consistent between shots.
3. Block Sol’s station and the shared bridge in Blackout. Match a hand on
   the cabin power switch to the exterior bow light. Check every transition
   at normal speed, on a backward seek and with motion reduced.

## Playtest questions

- Can a returning player find the ferry and finish both kinds of rescue
  without reading this plan?
- Can a player tell why the other lamp works differently after Share?
- Do the passenger encounters make the rescue feel personal?
- Where does a reaction need a longer hold, a closer shot or silence?
- Can someone following captions alone read every cue and recover from a miss?

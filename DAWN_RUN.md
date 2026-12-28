# The Dawn Run and cinematic overhaul

## Playable goal

Three months after Lumen, Marigold is boarding for her first scheduled dawn
run. Kit is a passenger. Before departure he can visit the galley, find his
window seat and catch up with Mara on the bridge. A mailboat loses its guide
in the glare of sunrise. Help it dock, decide how to spend the last few minutes
at the pier, and give Kit a chance to sleep for the journey.

This is an epilogue. The Convoy remains a flashback. Neither a new boss nor
a second ending choice belongs on the campaign board.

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

## Playtest questions

- Can a returning player find the ferry and finish both kinds of rescue
  without reading this plan?
- Can a player tell why the other lamp works differently after Share?
- Do the passenger encounters make the rescue feel personal?
- Where does a reaction need a longer hold, a closer shot or silence?
- Can someone following captions alone read every cue and recover from a miss?

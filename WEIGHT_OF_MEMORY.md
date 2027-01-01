# Last Light — The Weight of Memory

## What Mara needs

At Split Gate, Mara nearly turned the ferry around for her brother.
At Fracture, Kit answered a question she hadn't asked yet. Now he
can let her remember every flight. Before she gives him her answer,
she has to put someone else in charge of the 86 people behind her.

Build the fifth playable watch in The Captain’s Chair. Keep the
campaign choice in Kit's hands. Mara decides how to give up the helm
long enough to be his sister.

## Plan and acceptance criteria

1. **Recover the right flight.** Add Last Light after Fracture. Offer
   the latest earned ending first, then any other earned ending and
   Standard. Read the clear saved for each choice, including assisted
   wins and wins with scenes off. Verify mission, seed, rules and
   victory. A missing or damaged ending recording uses a clearly
   labeled sample alongside the earned story. Never attach an
   unrelated personal best. Standard plays an actual armed Beacon
   victory and stops before Kit decides. Preserve all earlier stars.
2. **Protect the cabin.** Use the combat simulation's mirrored volleys
   to group threats by scan, starting at four seconds and repeating
   every eight. Give Mara two seconds to tap the bound Focus key
   (default X) before the first returned shot. One shutter cycle covers
   all echoes in that scan. Silent scans need no input. A missed
   warning ends this watch with specific advice. Stop forecasting at
   Kit's victory. Play out the ferry's minute even on a fast clear.
   Keep the 120 Hz clocks together, including on late scans, pause,
   assignment, restart and focus loss.
3. **Show the threat.** Project the actual red copies, firing lanes
   and returned shots onto the forward glass. Show time remaining,
   guarded and quiet scans, and count only real attacks. Keep the
   control visible beside the warning. Distinguish states by shape
   and text with flashes off, high contrast and reduced motion.
   Check the five-row list, captions and decision on a laptop display.
4. **Give Sol the watch.** At 28 seconds freeze both clocks. Ask Sol
   to take the helm from engineering over Comms or come sit beside
   Mara on the bridge using Emergency power. Each has its own
   critical order, confirmation and later exchange. Keep crew safety,
   generator management, star thresholds and retry rules. Avoid
   claiming the Beacon is down while Kit is still flying.
5. **Stage the decision.** After the crossing, let Sol ask if Mara
   really wants the memories. Hold on Mara as she answers. For a
   saved ending, cut from the private exchange to the siblings after
   the drive was destroyed or linked. Show the break or connection
   in the animation. Only Share gives Mara firsthand memories. Use
   the established voices, timed captions, listening shots and a quiet
   beat between scenes. Honor voice level, story settings and exits.
6. **Bring it home.** Remember Sol's last successful assignment for
   each earned branch in the bridge profile. Revisit it in a short,
   voiced callback on The Dawn Run for the latest campaign ending.
   Leave unplayed branches, Standard, failures and guest saves
   independent. Keep old bridge files readable. Neither episode
   changes campaign history, flight records or the rescue rules.
7. **Verify and deliver Beta 9.** Commit each major change. Test the
   first and last legal tick, grouped and silent fire, late scans,
   both assignments, both endings, missing and corrupt files,
   old profiles, remaps, guest isolation and keyboard routes at
   30, 60 and 120 fps. Review rendered frames and listen through
   dialogue transitions. Run lint, strict type checks, the complete
   suite with branch coverage and a standalone smoke test. Push to
   GitHub, inspect the four platform jobs and verify the packages.
   Keep human testing and public release deferred.

## Implemented in Beta 9

The [bridge guide](CAPTAINS_CHAIR.md#last-light--the-weight-of-memory)
has the controls. In the private exchange, a childhood story about
bad dreams becomes the siblings’ way to ask for company. The 28
dialogue clips include six lines for the galley and a short edit of
Mara’s original “I want to know” from *What Mara wants*.

- [Recording checks](tests/test_light_recordings.py) distinguish the
  two ending files and exercise assisted wins, guests, old rules, bad
  data and a failed save. The last successful file survives a failed write.
- [Shutter tests](tests/test_light_watch.py) compare real mirror events
  with the bridge forecast. [Glass](tests/test_beacon_glass.py) and
  [finale](tests/test_memory_finale.py) checks cover the projected
  shots, shutters, the cut to Kit, expressions and stills.
- [Keyboard routes](tests/test_weight_of_memory.py) won three stars
  on both assignments for both endings. [Galley checks](tests/test_dawn_handover.py)
  verified that an older ending played last on the bridge cannot
  change the latest campaign morning.
- All 155 focused checks passed. The five bridge modules reached
  100% statement and branch coverage. Two offscreen 1080p runs at
  30 frames per second kept the recording at the correct tick across
  5,640 frames, including a reduced-motion route.

Human testing remains open. Check whether the first warning gives
enough time to act and whether the handover and Kit’s choice feel
like separate decisions.

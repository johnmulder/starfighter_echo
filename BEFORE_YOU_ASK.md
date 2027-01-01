# Fracture — Before You Ask

## The scene

Play the minute from Mara’s bridge. The Hunter paints a ring where
Kit flew on another pass. The echo keeps moving. The ring stays put.
Mara can use that information to get Marigold clear. Later, alone with
Sol on the intercom, she has to decide what her brother should hear.

Only Kit carries memories through a rewind. In the campaign he can
answer “Nine” as a new pass starts, before Mara asks how old he was when
Dad taught them the signal. She may then hear him die and forget the
whole exchange. The watch must distinguish the flight immediately after
that answer from a later victory in the very same sortie.

## Playable sequence

1. **Choose Fracture.** Append a fourth watch after Kestrel, clearly
   identified as a flashback. Preserve every existing star and unlock.
   Offer the latest verified campaign victory, a compatible best or a
   Standard demonstration with a real Hunter and echo. The old three
   watches and their ordering stay intact.
2. **Before launch.** Revisit the animated *Nine* exchange from the
   bridge when the selected recording follows it directly and the pilot
   has earned the chapter. Standard can re-stage an unlocked chapter.
   Older recordings without evidence use the ordinary radio path. Allow
   skip, pause and retry without replaying the whole introduction. Keep
   the flight at tick zero until the scene ends.
3. **Plot the danger.** During the first three locks at 3, 8 and 13
   ship seconds, tap the bound Focus key (default **X**) while a ring
   charges. Mark one strike for Navigation before it lands. The target
   comes from the active echo at lock time. Never move the target with
   the echo, even if it fades. Show the remaining chances, the marked
   echo, the impact and what happens to the tracking node at 9.5 s.
   An unplotted approach costs this watch and gives specific retry advice.
   A node hit is optional. Nothing alters Kit’s recording.
4. **Run the ship.** Route power and confirm orders with the existing
   keys. Freeze both clocks at 28 s for a private decision with Sol.
   Choose Mara’s open mic or the familiar sounds of the galley. Give
   each assignment its own circuit, critical order, response and ending.
   Only confirm work actually done. Let a completed battle give way to
   the crossing’s aftermath as the bridge continues to 60 s.
5. **After the crossing.** Stage an animated two-person conversation
   with the flight’s actual result in view. When Mara heard the answer,
   let her tell Sol what unsettled her. When she didn’t, let them talk
   about the flight they both saw. Record new performances with the
   established voices. Honor captions, muted voice, disabled story and
   reduced motion. Leave retry and exit available through the last line.

## Implementation and acceptance gates

- Commit the plan first. Separate recording provenance, simulation,
  graphics, performances, playable integration and delivery into
  reviewable changes. Keep the build offline and keyboard accessible.
- Save the latest Fracture clear even with assists or story off. Store
  the event with its own recording. Test direct retries, additional
  rewinds, gallery viewing, training, guests, old files and corrupt data.
  Never infer a conversation from a profile-wide unlock alone. Preserve
  campaign progress, best-flight ranking and both endings.
- Use the 120 Hz game simulation. Check early and late presses, expired
  marks, multiple echoes, node hit and miss, real and Standard flights,
  both assignments and all star outcomes. Run keyboard routes at 30, 60
  and 120 fps with pause, focus loss, remaps and retries.
- Inspect laptop-size captures of the menu, danger, decision and result.
  Listen to the exchanges in order. Check timing against captions and
  gameplay, including muted playback. Validate the actual actor and
  timing changes with automated tests.
- Label the build Beta 8. Run Ruff, strict mypy, the full suite with
  branch coverage and a standalone launch. Push to GitHub, inspect
  all four CI jobs and their logs, verify the archives and fix failures.
  Leave human testing and public release for later.

## Verification of the playable watch

The [keyboard routes](tests/test_before_you_ask.py) earned three stars
on all four conversation paths. Each compared the pilot’s files before
and after, excluding the updated bridge rating. The [memory tests](tests/test_fracture_memory.py)
cover skipping the opening, rewinding again, replaying the gallery and
returning to older saves.

The [plotter tests](tests/test_fracture_watch.py) check the first and
last valid tick of each window. Navigation selects starboard for a
mark left of center and port otherwise. The [window tests](tests/test_hunter_glass.py)
follow marks after the original echo fades. The [closing scene tests](tests/test_fracture_finale.py)
exercise the expressions, speaking portraits and node readout.

All 109 focused checks passed. Statement and branch coverage reached
100% in the five bridge modules. The [bridge guide](CAPTAINS_CHAIR.md)
explains how to reach either version of the watch. A later human session
can check whether players spot the fixed ring and understand why Mara’s
account changes after another rewind.

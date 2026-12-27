# Mara’s watch

## Character plan

Mara captains Marigold. She wants her ordinary dawn route back. Her
brother thinks she has always been the brave one. Her crew knows she
checks a passenger count twice when she’s frightened. At Split Gate
she almost turns back for Kit with 86 people aboard. She has to decide
what she can ask of him, and what she is prepared to carry herself.

1. **Give the siblings two accounts of the same flights.** Add a
   captain’s log alongside Kit’s for every campaign route, including
   The Convoy. Let her disagree with Kit about the soda bet, remember
   painting over the scratches on his fighter and explain what happened
   when she folded her mic away. Give her a crew, everyday work, a dry
   sense of humor and a wish beyond getting through the next minute.
   Reveal the rest of each entry as its events happen.
2. **Put the captain on the bridge.** Add short animated scenes to
   Porch light, Blackout, Stolen coordinates and Nine. Show her requesting
   the dawn run, rerouting the cabin lights, recognizing Kit’s fighter
   and regaining her composure. Use the established voice, caption
   format and skippable scene controls. Leave space after the music.
3. **Give Mara a say in the decision.** Let Kit ask what she wants
   before either choice. She can admit what almost happened at the
   gate, ask for the link and still respect a refusal. Keep both endings
   available. In one she offers to listen, in the other she sets a
   condition on future flights. Bring both home to the dawn ferry.
4. **Let her respond to the player.** Use short calls triggered by
   events she can witness, including restored communication and the
   rescue launch’s condition. Keep urgent calls first. Preserve the
   blackout, the question in Fracture and the distinction between an
   active recording, Kit’s memory and Mara’s knowledge on this pass.
5. **Protect continuity and accessibility.** Use the existing progress
   and ending snapshots, including the ending that framed the rescue.
   Avoid new save requirements or changes to combat, score, unlocks
   and replay timing. Keep optional reading and conversation available
   with automatic scenes off. Support keyboard remapping, muted voice,
   reduced motion, replay, skip and pause.
6. **Verify and ship.** Commit each major piece separately. Test fresh
   and existing profiles, both endings, interrupted dialogue, radio
   priorities and all reveal conditions. Check caption and audio timing,
   inspect laptop layouts, measure branch and line coverage, build and
   smoke-test the Mac app, push to GitHub and inspect CI for the final
   commit.

## Playing Mara’s story

To play as Mara, choose [The Captain’s Chair](CAPTAINS_CHAIR.md) from
the title screen. The campaign and bridge watches have separate saves.

Use **X** on an available campaign route, then **Left** or **Right**
to change authors. Each of Mara’s entries starts with two lines.

| Route | When the rest appears | What to listen for |
| --- | --- | --- |
| Split Gate | Clear the gate | The dawn run request after Kit’s answering light |
| Blackout | Destroy the jammer | The soda bet after radio contact returns |
| The Graveyard | Recover the recorder | The painted stripe on the nose of Echo 07 |
| Fracture | Hear the whole question and retry in the same sortie | Mara folding her microphone away in *Nine* |
| Last Light | Choose an ending | Her response to carrying the memories or hearing about them |
| The Convoy | Dock Kestrel | A call for medics after a hit or a wave after an unscathed three-lane defense |

The radio yields to tactical calls. An interrupted line can play on a
later pass. With automatic scenes off, both logs remain accessible,
but unlocking *Nine* still requires hearing the question with scenes on.

At the decision, **X** opens *What Mara wants*. Finish the six lines
or press **Esc** to return to the same choice. **Z** selects an ending.
Both endings add the conversation to **Story scenes**, including on
profiles that completed Last Light before this update.

## Verification of the character update

The focused run covered the app, campaign, bridge, films, logs, radio
and rescue. All 100 tests passed. The new log and bridge modules each
reached 100% statement and branch coverage. The tests exercise both
endings through keyboard input, replay saved choices, check all 86
passenger lights, and compare moving and reduced-motion frames.

The 24 new recordings run for 75 seconds in total. The 20 bridge shots
leave at least 0.63 seconds between the end of a take and its cut.
All 139 captions in that build had a matching mono FLAC. The chapter scores
keep their original timing. Seeking back from the bridge restores the
score for that part of the scene.

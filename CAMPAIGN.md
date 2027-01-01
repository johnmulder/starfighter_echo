# Starfighter Echo campaign

Kit has one minute per flight to protect the Marigold, the last ferry
out of Lumen. His sister Mara has 86 people aboard. The Echo drive lets
Kit remember earlier flights. Mara knows only what she sees on this pass.

As the terminal lights go out, the blockade orders every ship back to
Lumen. Its barred gate symbol appears again when the jammer cuts in, the
Vault takes Kit’s recorder and the Hunter copies his route. The same mark
identifies the Beacon behind the copies.

In *Porch light*, Mara reaches for reverse while she waits for Kit to
answer. In *What Mara wants*, she tells him what she nearly did. This time
the shot holds until she lets go.

The five boss missions build on [Split Gate's original handoff](IDEA.md).
See the [player guide](README.md) for controls, [combat notes](COMBAT.md)
for boss attacks and [replay notes](TACTICS.md) for practice and comparison.

Each flight plan offers a [guided rehearsal](FLIGHT_ACADEMY.md#guided-flight)
before launch. The [mission mastery plan](MISSION_MASTERY.md) maps each
maneuver to its briefing, rehearsal and retry feedback. The Hunter bait
and silent recording remain optional tactics in campaign combat.

## Mission design

Relays open at 16 seconds. Hold all required targets together for half a
second to expose the core. Each mission adds a reason to plan the next
flight while flying this one.

| Mission | What changes in combat | Story consequence |
| --- | --- | --- |
| Split Gate | A recording can hold either wing while Kit takes the other. | The carrier falls. Kit answers Mara's porch-light signal in the victory scene. |
| Blackout | At 4 seconds, the jammer cuts contact. An echo must hold left. Kit must cross the dashed line to the right during the long light at 14 seconds and hold right. | Two short flashes and one long guide Kit through the blackout. Linking restores the radio. |
| The Graveyard | Two different echoes must hold opposite wings. Destroy the turret so Kit can hit the center during the overlap. | The wrecks carry Kit's serial number. In *Stolen coordinates*, the Hunter copies the route of the first echo from the winning formation. |
| Fracture | The Hunter marks a position from a current echo and strikes 1.5 seconds later. Baiting the 8-second lock onto the node cuts tracker reinforcements. | The Hunter drains the drive. Kit can answer Mara's question before she asks it on the next pass. |
| Last Light | The Beacon mirrors recorded volleys during 0.75-second scans starting at 4 seconds and repeating every 8 seconds. Dodge the returned fire or leave each scan silent. | With the ferry safe, Kit and Mara decide who will remember the lost flights. |

A new sortie starts with empty slots. The first three missions allow
unlimited relaunches. On Arcade, Fracture allows six and Last Light five.
Story adds three to each limit and Ace subtracts one. Relaunching costs
a charge even if you discard the recording. Restarting a sortie restores
the allowance and keeps completed missions and best flights.

## What carries forward

- **The logs.** Press **X** on an unlocked route and use the arrows to
  compare the siblings’ accounts. [Mara’s log](MARA.md) follows the
  captain on the bridge. Her Last Light entry follows the most recent
  ending. Her account of the rescue stays with the ending in effect
  when you last saved Kestrel.
- **The question.** With Story scenes on, Mara asks how old Kit was when
  he learned the signal. Let the call finish, then retry in the same
  Fracture sortie to trigger *Nine* and reveal both full logs. An
  interrupted question can play again.
- **The crossing.** [*From both sides*](BLACKOUT.md) follows your Blackout
  win. The two short flashes start at 12.5 and 13.25 seconds. The long
  flash starts at 14 seconds and lasts for your difficulty’s crossing
  window. Crossing enables the right switch. Both switches must stay lit
  together for half a second before Mara can answer. The film cuts ahead
  to the final two seconds of a long wait, then to safety after contact.
- **The decision.** Each Last Light clear offers both endings, even with
  automatic scenes off. Press **X** to hear Mara’s answer before you
  decide. Finishing or skipping the conversation restores your previous
  selection. Destroy the drive and Kit keeps his memories alone. Share
  it and Mara remembers with him. Both choices unlock *What Mara wants*.
- **The gallery.** Each ending keeps its latest winning formation, the
  cumulative counts of manual rewinds and lives lost, and whether Kit
  answered Mara. Fatal hits, beams and Hunter strikes count as losses.
  Timeouts do not. *From both sides*, *Stolen coordinates* and *Twelve
  aboard* also keep their own winning flights.
  If a recording is missing, the gallery looks for a best clear of the
  same mission.
- **The dialogue.** Four or more losses change Kit's Last Light briefing
  and take priority over the remembered question in the shared ending.
  The choice itself stays open.

## The Convoy

Either ending opens [a playable flashback](CONVOY.md) to the minute
between The Graveyard and Fracture when a blast separated twelve of
Marigold's 86 passengers from the ferry. Protect their rescue launch until
it docks. After destroying the drive, Kit tells Mara what she missed.
After sharing it, she remembers how the crossing felt. The flashback
leaves both endings and the five original mission records intact.

## The Dawn Run

[The epilogue](DAWN_RUN.md) opens three months after Lumen. It follows
the latest Last Light choice even if the player rescued Kestrel under a
different ending. The lamp exercise takes place before Marigold casts
off. Kit sleeps through the crossing, as Mara wrote in her log.

## The Captain’s Chair

[Mara’s five playable watches](CAPTAINS_CHAIR.md) follow the same
crossing from the ferry. Kestrel is the rescue between The Graveyard
and Fracture. Sol and Mara hear each other over the ship’s intercom
during Blackout. The lamp operates on Kit’s signal schedule. Fracture
follows the Hunter’s locks. In Last Light, the Beacon returns fire
on the same scans as in the selected flight. Sol’s assignment carries
into The Dawn Run for that ending. Bridge progress unlocks no campaign
missions, gallery scenes or endings.

## Historical verification

These scripted routes tested two campaign builds before the combat overhaul.

### Original campaign, `ce89720`

The baseline had 63 passing tests. The campaign build passed Ruff, strict
mypy and 106 tests. All 15 mission and difficulty combinations cleared
and replayed correctly after backward seeks. Keyboard tests covered menu
navigation, loading progress, exhausted rewinds, both endings, auto fire
and a pre-campaign Split Gate recording.

| Mission | Echoes | Arcade winning flight | Offscreen frame time, 95th percentile |
| --- | ---: | ---: | ---: |
| Split Gate | 1 | 26.60 s | 1.73 ms |
| Blackout | 1 | 26.60 s | 1.83 ms |
| The Graveyard | 2 | 22.46 s | 1.74 ms |
| Fracture | 1 | 26.29 s | 1.83 ms |
| Last Light | 1 | 23.96 s | 1.99 ms |

The separate rendering test filled three slots with copies of recorded
paths and drew 1,080 frames per mission at 1920 × 1080. It timed the
preceding simulation step and the draw, including the HUD. It excluded
window scaling, display presentation and physical input latency.

### Revised campaign, `5a55d6d`

Ruff, strict mypy and 136 tests passed. At 60 updates per second, each
fresh profile completed the campaign in 11 launches with six manual
rewinds and no deaths. Flight times exclude scenes and menus.

| Difficulty | Last Light strategy | Decision | Total flight time |
| --- | --- | --- | ---: |
| Story | Dodge copies | Destroy | 231.27 s |
| Arcade | Silent recording | Share | 233.91 s |
| Ace | Silent recording | Destroy | 234.18 s |

A separate test varied the right-to-center turn from 16.500 to 20.500
seconds in 125 ms steps. It kept the other inputs fixed, including the
Ace dodge, the node tactic and the Last Light dodge route. Each cell
counts clears out of 33 timings. The Graveyard requires no return turn.

| Mission | Story | Arcade | Ace |
| --- | ---: | ---: | ---: |
| Split Gate | 33 | 28 | 21 |
| Blackout | 33 | 31 | 25 |
| Fracture | 33 | 25 | 12 |
| Last Light | 33 | 33 | 23 |

Arcade Fracture had cleared 11 of 33 timings in the original build. All
15 mission and difficulty combinations cleared with keyboard inputs
sampled at 30, 60 and 120 Hz. Original replays reproduced their paths,
shots, hits and outcomes.

Both builds launched in native Mac windows with temporary profiles.
Extracted ZIPs passed signature and startup checks. The audio checks
covered 71 voice clips and nine chapter scores in the original build,
then 98 clips and 11 scores in the revision. Each file matched its source
and decoded successfully.

## Player study

Use the [Flight Academy observation sheet](FLIGHT_ACADEMY.md) for five
first-time pilots. The target is four linking within three launches.
No human success rate has been recorded.

After those launches, ask players to predict where a saved ship will fly
and when it will vanish. Check whether they can review a clear and find
Blackout unaided. Ask returning pilots how the Hunter learned the route,
why Kit answered early and which flights Mara will remember in each ending.
Record their words separately from the observer's interpretation.

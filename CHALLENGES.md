# Challenges and pilot progression

All four **Challenges** modes are available offline from the first launch.
Choose a difficulty independently of the campaign. Only Elite encounters
allow rewinds. Menus, replays and [takeovers](TACTICS.md) cost no flight time.

## Scored modes

- **Daily challenge.** The local date selects a mission, one of four seeds
  and one extra goal. Last Light can supply an armed or silent recording.
  Meet the displayed goal and defeat the boss in the same flight. The
  fastest qualifying clear wins for that date and difficulty. A flight
  crossing midnight keeps its launch date. **Try again** then returns to
  the refreshed menu. Select **Daily challenge** to launch the new flight.
- **Boss rush.** Clear all five bosses in order with prepared echoes.
  Story grants two spares, Arcade one and Ace none. Choose **Use spare ship**
  after a loss or from Pause to retry that boss. Each split includes earlier
  attempts at that boss. Only a complete run can set a record.
- **Survival.** Fight escalating waves without a carrier. Each completed
  minute adds that flight as an echo. Keep the last three, your position,
  remaining shields and any brief invulnerability. On defeat, longest time
  wins, with squadron kills breaking ties. Restarting or leaving forfeits
  the run.
- **[Elite encounters](ELITE.md).** Fight all five bosses with new,
  coordinated enemy squads. Start with prepared wings or record your own.
  Each boss and difficulty has a fastest clear and a separate replay.
  Ties favor fewer echoes. These scores stay out of campaign grades.

## Campaign grades and medals

Zero to four marks earn **D**, **C**, **B**, **A** or **S** respectively.
Earn one each for clearing by 35 s, clearing by 28 s, linking by 17.5 s
and using the minimum formation. The time marks stack. The minimum is two
echoes in The Graveyard and one elsewhere.

**Precision** requires a link by 17 s. **Efficiency** requires a clear by
30 s with the minimum formation. **Ingenuity** depends on what happened
during the winning flight.

| Mission | Ingenuity requirement |
| --- | --- |
| Split Gate | Bring one echo and link after it fades. Shots in flight still count. |
| Blackout | Have the same echo hit the left relay and destroy at least five escorts. |
| The Graveyard | Have echoes land at least 48 of the 95 turret hits. |
| Fracture | Lure the Hunter into destroying the tracking node. |
| Last Light | Have an echo hit a relay and leave every copy unarmed. |

The pilot record keeps the highest grade, all earned medals and fastest
clear independently for each mission and difficulty. Fewer echoes break
campaign time ties. Each mission medal counts once across difficulties.
Titles advance from Cadet to Pilot at 3 distinct medals, Flight Leader at 6,
Squadron Leader at 10 and Ace at 15.

## Rewards and records

The Hangar offers five cosmetic finishes. Echo 07 is standard. Earn Northstar
with a campaign medal, Daybreak with a Daily success, Crownfire with a full
Boss rush and Aurora with a recorded Survival time of at least 60 seconds.
All finishes share the same cockpit, speed and weapons.

Toggle the amber **PB** ghost in **Pilot record** or from Pause when a
matching best exists. Campaign, Daily and Elite flights support ghosts.
The recording follows its old path, takes no slot and cannot fire, collide
or draw enemy fire. A new best still lets you review the flight alongside
the previous ghost.

Opening Challenges fills missing pilot records from compatible campaign
bests. The [combat overhaul](COMBAT.md) separated old and new campaign,
Daily and Boss rush times. It preserved grades, medals, unlocks and Survival
records. Challenges leave campaign progress and Academy reports unchanged.
Guest records last only for the guest session.

## Verification

The [Daily test](tests/test_challenges.py) checks each formation on Story,
Arcade and Ace with seeds 76, 305, 524 and 832. Each row gives independent
extremes across 12 flights. These results matched both the original challenge
build (`73bd020`) and the replay build (`bd790c8`).

| Encounter | Slowest clear | Latest link | Fewest kills | Kill goal |
| --- | ---: | ---: | ---: | ---: |
| Split Gate | 26.667 s | 16.492 s | 22 | 18 |
| Blackout | 24.025 s | 16.492 s | 8 | 8 |
| The Graveyard | 22.525 s | 16.533 s | 9 | 9 |
| Fracture | 26.292 s | 16.492 s | 12 | 11 |
| Last Light, armed copy | 24.025 s | 16.492 s | 9 | 9 |
| Last Light, silent copy | 26.667 s | 16.492 s | 15 | 9 |

All 72 scripted clears met all three goals (clear by 28 s, link by 17 s and
meet the kill quota), passing 216 checks. Other tests cover missed goals,
midnight rollover, spare timing, record migration, guest isolation and ghost
visibility. Scripted routes completed Boss rush, reached five minutes in
Survival and earned all 15 campaign medals on each difficulty.

Build `73bd020` passed Ruff, strict mypy and 198 tests. The Apple Silicon
app launched with a temporary profile. The extracted ZIP passed signature
and startup checks. All 98 voice recordings and 11 chapter scores matched
the source files and decoded successfully.

## Human playtest

Check whether pilots can distinguish the amber PB from an armed echo,
explain a missed Daily goal and account for retry time in a Boss rush split.
Before raising quotas, observe Blackout, The Graveyard and armed Last Light.
Some scripted clears reached those quotas exactly.

# Starfighter Echo · host guide

For the [Beta 2 and Beta 3 comparison](BETA2_STUDY.md), use the archived
game, preview, handout and protocol for that study. This guide covers Beta 9.

Keep two groups separate. Use build and handout **1.0.0-beta.9** for
pilots. Exclude earlier participants and anyone who has seen a walkthrough
from both first-time groups.

## Opening preview · 2–3 fresh viewers

With permission, play **Starfighter-Echo-First-Look.mp4** once. It runs
53 seconds and includes the opening and flight plan. Give no introduction
to the story or controls. Withhold the trailer, game and handout.

Ask only **“What’s happening here, and what do you plan to do first?”**
With consent, write down their words privately before interpreting them.
Listen for the threatened ferry, the pilot’s role and a useful first flight.
If they see the threat but have no plan, revisit the briefing. If they can
name the controls but miss the rescue, revisit the scene. Keep these viewers
out of the pilot group.

## Invitation for Mac pilots

> Would you try the opening of a space game I’m making? I’d like to see
> what makes sense on a first play. It takes about 15 minutes on your
> Mac laptop, using the keyboard. No gaming experience or preparation
> needed. This is an early build and macOS may block it. We can use my
> laptop if that happens. Taking part and sharing feedback are optional.

Ask whether **About This Mac** says **Chip** or **Processor** and which
macOS version they use. Never request a serial number or a screenshot.
Agree on a time privately. Keep recruitment details out of the study.

## Before the session

- Aim for at least five different first-time pilots. Record the Mac group separately
  from later Windows and Linux sessions. Include both Mac architectures
  if available. Check each platform before making claims about it.
- Give participants only [the handout](PLAYTESTER.txt) and the matching
  archive. Use `macOS-arm64` for Apple Silicon or `macOS-x86_64` for Intel.
  Keep the preview, trailer, README walkthrough and your notes out of sight.
- Use the [draft checksums](RELEASE.md#prepare-the-draft) to check the
  file. Have an already tested laptop ready. Back up its [pilot folder](README.md#saved-data)
  with the game closed. Never ask a participant to override a security warning.
- Keep a private copy of the [observation sheet](playtest-sheet.csv) outside
  Git. Use a session number, never a name. Record the group, build and actual
  system used for each run, including any fallback to the host laptop.

## Run one 15-minute session

| Minutes | What to do |
| --- | --- |
| 0–2 | Ask separately for permission to observe and take anonymous notes, and for the local guest report described in the handout. Participation is voluntary. Stop on request. Leave declined data blank. |
| 2–4 | Let the pilot unpack and launch. Time opening the app to the title. Record any block and the warning without paths. A blocked install stays in the install count even if the pilot switches laptops. |
| 4–10 | Say “Try the opening. Use whatever in-game help you like.” Let the pilot follow the handout. Watch their first menu choice on returning to the guest title and time it to first launch. Leave Arcade selected. Observe until the first link or three campaign launches, whichever comes first. Record whether they rewound before a hit. |
| 10–13 | Ask the three questions below before explaining anything. Then ask what they could hear and read. Let them find the next mission or return to training. |
| 13–15 | Return to the title. Choose **End playtest**. Let the pilot skip or answer with Left / Right, then choose **Finish session**. Ask separately before retaining or receiving the numbered JSON. Confirm that the original pilot is back. |

Record whether the pilot found **Guided flight** independently and whether
they finished it. The report counts each guided pass as lesson activity.
Use your notes to distinguish it from standalone lessons. Only regular
campaign launches count toward the three-launch window.

If time runs short, record the interruption. If the pilot requests help,
give it and record when. Keep coached or repeat runs separate. If local
reporting is declined, offer a demonstration or a separate unrecorded
session on a spare profile. A pilot may withdraw a report at any time.
Remove declined files from the host laptop and any working copies.

## Debrief the pilot

1. “What were you trying to prevent?”
2. “What did the first flight give you?”
3. “What could you have done while you were still safe?”

If timing is unclear, ask “What opens the armor?” Record volunteered and
prompted answers separately. A link after a fatal hit does not show whether
the pilot knew they could rewind safely.

For the first five uncoached pilots, aim for **four who can explain the
rescue** and **four who can explain the maneuver**. Score each separately.
The rescue means recognizing the danger to the ferry. Names and numbers
are optional. The maneuver requires voluntary rewind, an echo repeating
shots and both relays lit together. Mark missing answers as unknown.

## Score the observation sheet

Copy the [current CSV](playtest-sheet.csv) to a private folder. For an
older sheet, transfer values by matching column names and confirm the new
fields from the host's notes. Keep the original row order. Use a separate
sheet for each distributed archive set. Leave unused cells empty.

| Fields | Entry |
| --- | --- |
| `session_code`, `group`, `build` | Unique anonymous code, `preview` or `pilot`, and exact version such as `1.0.0-beta.2`. Never use the same person twice. |
| `first_time`, `notes_consent`, `coached` | Use `yes` or `no`. Only yes, yes, no qualifies. Leave `help_given_at` blank unless a host helped. In-game hints are allowed. |
| Preview | Code `explains_rescue`, `identifies_pilot` and `useful_first_action`. Keep the actual answer in `preview_response`. |
| Pilot | Enter matching `handout_version`, `system` (`macOS`, `Windows` or `Linux`) and `install_result` (`ok`, `blocked` if unable to play, or `fallback` if blocked but played on a spare). |
| Timing and stops | Use whole seconds from app open to title and from guest title to first campaign launch. Use `stopped_early` for a pilot choosing to stop before the observation window ends. |
| Debrief | Use `yes`, `no` or blank for each `explains_*` field. Leave `explains_maneuver` blank for automatic scoring. Keep the prompted answer in `prompted_armor_response` only. |
| Optional JSON | Only with `local_report_consent` and `private_share_consent` both `yes`, enter a path relative to the sheet, such as `001/playtest-0001.json`, in `report_file`. |

With the [development environment](README.md#development) installed, run

```sh
uv run --no-sync python -m echo.observations /path/to/private/playtest-sheet.csv
```

Review excluded and missing sessions first. The tool checks for duplicate
codes, reused files, conflicting scores and mismatched versions or systems.
It cannot recognize a renamed copy on a different disk or a returning
player with a new code. It prints aggregate counts without quotes, paths
or session codes. Review the first five eligible interviews in sheet order.
An unknown answer that could change the result keeps it inconclusive.

## Review guest reports alone

Keep one original `playtest-*.json` per consenting first-time pilot in a
separate numbered subfolder. Files from different machines often have the
same name. Never upload them to an issue, commit, artifact or release.
Keep observations separate. Agree with pilots when the files will be deleted.

Run this command on the folder of eligible reports or individual files.

```sh
uv run --no-sync python -m echo.study /path/to/consented-sessions
```

- Check each file against the sheet. The tool cannot detect prior experience,
  coaching, different copies of the same session or a change of laptop.
  It counts repeated paths once. An unreadable input or no valid reports
  produces a nonzero exit code.
- The target is **at least 80% linking within three launches** among at
  least five evaluable pilots on the same build and OS family. A link counts even if
  the pilot dies later. Practice never consumes a campaign launch.
  A slower speed, aim assist or adaptive pace before the result puts a
  session in the assisted group. High contrast alone keeps it eligible.
  A change from Arcade before a result, no attempt, or fewer than three
  attempts without a link cannot establish a miss. Interrupted flights
  count toward the three slots. Without a recorded link, an interruption
  leaves the result unresolved. Report these counts alongside the ratio.
- Review [flight milestones](FLIGHT_ACADEMY.md#uncoached-playtest), training,
  readability and optional feedback. Report installs separately from gameplay.
  Keep legacy data, repeat pilots, partial sessions and automated runs visible
  as separate categories. Report comprehension from the notes separately
  from links in the game reports. If pilots understand the maneuver but
  struggle to link, check aim, timing and visibility before difficulty.
  A small group is exploratory.

- Reproduce each blocker with the same build, OS family, controls and
  settings. Record the steps, expected result, actual result, frequency
  and impact. Prioritize launch failures, crashes and save loss. For a
  repeatable slowdown, offer a separate run with [diagnostics](README.md#local-diagnostics).
  Keep crash files private. Retest changes with new pilots before release.

The offline summary counts each milestone once per unassisted Arcade session through
the first link or third launch, including unresolved sessions. A useful
rewind recorded a viable wing. A hit can also yield a usable wing.
Neither tells you why the pilot chose an action. Use the debrief for that.

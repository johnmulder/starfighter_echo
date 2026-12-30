# Desktop compatibility plan

## Player experience

A player should be able to unpack the game, start it with a keyboard,
play offline and keep progress across upgrades. The Mac app stays a
Finder bundle. Windows gets an executable and its runtime in one folder.
Linux gets the same arrangement in a tar archive that preserves file
modes and library links. Build on each target OS with Python 3.13 and
the locked dependencies. Players need no Python installation.

## Milestones and acceptance checks

1. **Profiles and playtests.** Keep the Mac profile in
   `~/Library/Application Support/Starfighter Echo`. Use
   `%LOCALAPPDATA%\Starfighter Echo` on Windows and
   `$XDG_DATA_HOME/starfighter-echo` on Linux. Test default locations
   when those variables are absent or relative. On first use, copy the
   old profile if the native directory is absent. Preserve campaign
   choices, settings, replays, trial records and playtest reports.
   Keep the original, give an existing native profile priority and
   handle a failed copy without publishing partial progress. Exercise
   non-ASCII paths, relaunch, guest sessions and the smoke test.
   Remove Mac-specific wording from shared screens.
2. **Desktop builds.** Use one PyInstaller specification with the same
   entry point and assets. Preserve the Mac icon, bundle identifier and
   ad hoc signature. Use the interceptor icon on Windows and Linux.
   Provide commands that work from PowerShell and POSIX shells. Keep
   the Make targets for existing development workflows.
3. **Archive verification.** Produce a ZIP for macOS and Windows and a
   compressed tar archive for Linux. Identify the platform and CPU in
   each filename. Extract into a fresh directory, compare packaged
   assets with the source and run the extracted game outside the
   checkout. Verify the Mac signature. Use an isolated profile, SDL
   display and audio drivers, and a timeout. A missing asset, broken
   launcher, incorrect launch guide or failed verification must fail the
   build. Check the two-flight rescue and save reload from a temporary
   profile. A window closed before the checks finish fails the run.
4. **Continuous integration.** On pushes to main and pull requests, run
   independent macOS, Ubuntu and Windows jobs. Check locked installation,
   Ruff, strict mypy, source launch, the full test suite with branch
   coverage and the packaged game. Upload the verified archives as
   workflow artifacts. Inspect each job and its coverage report, fix
   failures and verify the final commit on all three systems.
5. **Player and developer guides.** Document extraction, launch,
   platform-specific saves, recovery and rebuilding. Distinguish
   automated checks from physical display, audio and controller testing.
   Record which configurations were exercised and any limitations.

## Manual checks for a release candidate

On each target laptop, run the extracted game with the network off.
Use the keyboard to launch a mission, focus and fire, save an echo,
switch windows, resume and complete the link. Listen for both the
dialogue and the score. Check the captions with voice muted. Resize
the window and try the menus again. Quit, relaunch and verify that
settings, progress and recordings persist. Check that an isolated guest
session leaves the main pilot untouched.

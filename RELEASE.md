# Starfighter Echo release plan

## First beta · v1.0.0-beta.1

Prepare a **draft** GitHub prerelease. Keep the build offline, playable
with a keyboard and compatible with existing saves. The public repository
and its CI artifacts remain accessible as before. Publishing the release
is a separate decision.

## Milestones and acceptance checks

1. **Identify the build.** Use the same beta version in the game, reports,
   package metadata and draft. Keep the commit SHA with the release.
   Track macOS on Apple Silicon and Intel, Windows x64 and Ubuntu x64 separately.
2. **Run a structured study.** Provide a host script, participant handout,
   consent text and an observation sheet. Recruit at least five first-time
   keyboard pilots across the three systems. Aim for four of five linking
   within three uncoached Arcade launches. Record incomplete sessions and
   training separately. Add optional end-of-session feedback and an offline
   report summary. Verify older reports and guest isolation.
3. **Investigate friction.** Check first launch, a missed timing window,
   repeating the same wing, retries, difficulty selection and the path
   back to training. Reproduce specific problems with keyboard input. Keep
   help optional and respect remapped controls, captions and reduced motion.
   Preserve difficulty choices, replay rules and earned records. Retest
   fixes with new pilots. Separate observed player behavior from scripted
   tests in every finding.
4. **Make failures diagnosable.** Offer explicit local consent for frame
   timing and crash reports. Show what is collected, where it goes and how
   to delete it. No automatic uploads. Avoid player identifiers, input,
   exception messages, paths and saved game data. Test opt-out, isolation,
   persistence, storage errors and preservation of the original exception.
5. **Package and sign.** Exercise the normal keyboard flow in each extracted
   build. Verify the Mac signature. Support a Developer ID and notarization
   on a configured Mac and Authenticode on a configured Windows machine.
   Fail visibly when an explicitly requested signing step fails. Disclose
   the signature status of the files actually delivered. Include launch,
   backup, reporting and troubleshooting instructions.
6. **Show the game.** Capture actual combat, bridge and narrative screens
   without real pilot data. Edit a short trailer from game footage and
   existing audio. Check readable captions, pacing, audio and video lengths
   and playback. Keep media with the draft.
7. **Verify and stage.** Commit coherent milestones, run Ruff, strict mypy,
   the full branch coverage suite and the packaged smoke tests. Push to
   main, inspect all four native CI jobs and fix failures. Verify downloaded
   file hashes and contents before uploading versioned builds, checksums,
   tester materials and media to the draft. Verify the draft, target commit
   and attachments after upload.

## Decision before public release

Review actual install and first-flight observations on all three systems,
any crashes or save problems, readability at laptop sizes and the study
results. A missing participant, unanswered question or incomplete run is
an open item. Recheck changed builds and signatures. Do not publish from
a green CI result alone.

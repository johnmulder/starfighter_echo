# Starfighter Echo release plan

## The Captain’s Chair — Signal Your Own Flight · v1.0.0-beta.7

Prepare a **draft** GitHub prerelease. Keep the build offline, playable
with a keyboard and compatible with existing saves. The public repository
and its CI artifacts remain accessible as before. Publishing the release
is a separate decision. Keep earlier builds and observations separate.

## Milestones and acceptance checks

1. **Identify the build.** Use the same beta version in the game, reports,
   package metadata and draft. Keep the commit SHA with the release.
   Track macOS on Apple Silicon and Intel, Windows x64 and Ubuntu x64 separately.
2. **Run a structured study.** Provide a host script, participant handout,
   consent text and an observation sheet. Test the preview with two or
   three fresh viewers. Recruit at least five different first-time pilots.
   Measure rescue comprehension, two-flight understanding and links within
   three uncoached Arcade launches separately. Aim for four of five on each.
   Track incomplete sessions and training. Check older reports and guest isolation.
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

## Signing on a release machine

Use [the locked development setup](README.md#development) on each target.
The normal `uv run --no-sync python package_game.py` uses no publisher
credentials. CI produces ad hoc signed, unnotarized Mac bundles, unsigned
Windows executables and Linux tar archives. A checksum detects a changed
download when compared to a trusted copy.

Each archive includes a platform-specific `START HERE.txt` beside the
launcher. The packager verifies it against the exact version and signing
mode after extraction. The Mac guide sits outside the app bundle.

For a publisher build, start from a clean checkout with an empty output
folder. Avoid confusing a previous archive with the result of a failed
command. Keep credentials out of the checkout and logs.

- **Mac.** Install a Developer ID Application identity in Keychain and
  configure a [notarytool keychain profile](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow).
  Set `ECHO_MAC_IDENTITY` to the full certificate name beginning with
  `Developer ID Application: ` and `ECHO_NOTARY_PROFILE` to the profile name.
  PyInstaller signs nested binaries with the hardened runtime. The signing
  command sends a ZIP to Apple, waits for acceptance, staples the ticket
  to the app, then verifies the fresh extraction with stapler, Gatekeeper
  and codesign. Repeat on the other Mac architecture.
- **Windows.** Use a Windows SDK shell with [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool)
  on PATH. Use a code signing certificate in the current user's personal
  store. Set `ECHO_WINDOWS_CERT` to its 40-character hexadecimal thumbprint
  and `ECHO_TIMESTAMP_URL` to the issuer's HTTPS RFC 3161 service.
  The command signs the launcher using SHA-256 and retrieves a timestamp.
  It verifies the extracted executable under Authenticode policy.
- **Linux.** Use the regular build and check the tarball against the
  distributed SHA-256 list. The `--sign` option is unsupported.

Run `uv run --no-sync python package_game.py --sign` only when ready to
contact the signing services. It writes publisher builds to `dist/signed/`.
Routine builds remain in `dist/`. Treat any nonzero exit as a failed build.
The automated tests simulate the services. Real publisher builds still
need credentials and first-launch checks on separate laptops.

## Prepare the draft

1. Select the full commit SHA with all four successful native jobs.
   Download those four artifacts. Confirm their names, CPU types, byte
   counts and SHA-256 digests against the run. Recheck the extracted
   launcher and game assets. For a publisher release, replace the
   corresponding CI artifacts with verified signed builds of that SHA.
2. Capture stills on a temporary pilot with
   `uv run --no-sync python -m tools.capture_beta`. Review the six PNGs
   in `dist/beta7/screenshots` and the one-minute trailer with sound.
   Its relay close-ups use half speed. Check the separate 53-second
   opening preview with and without sound. Keep both videos and the
   stills out of the [pilot session](PLAYTEST.md).
3. Stage only the archives, handout, preview, trailer and stills. Generate
   `SHA256SUMS.txt` from these exact files. In the download directory
   check the list with `shasum -a 256 -c SHA256SUMS.txt` on Mac or
   `sha256sum -c SHA256SUMS.txt` on Linux. For an individual file, compare
   `shasum -a 256 FILE` or PowerShell `Get-FileHash FILE -Algorithm SHA256`
   with its entry.
4. Create a GitHub draft prerelease targeting the verified SHA. Include
   signature status, controls, install steps and known limits in the notes.
   Check the draft flag, target, attachment names, sizes and digests after
   upload. Keep it unpublished. Use local copies for private playtests.

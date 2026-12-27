# v0.2.0 owner-testing release gates

Governing standard: Upshaw HA design and development standards v1.7.0, commit 9e2567208ed8cc1c5d40f56fd9ccecb214f3edd3. Project-specific owner-approved compact bordered rounded-rectangle controls override the shared capsule convention. Existing signed-off branding and speaker interface are preserved. Do not submit to the public Marketplace catalog. The repository's current visibility is public; no visibility change is performed.

Automated local tests, actual Home Assistant API lifecycle matrix, and desktop/mobile browser CI must pass on the candidate commit before the regular numbered release. The release workflow is scoped to this version and owner repository; it builds the integration-only installable ZIP, verifies its checksum, publishes a non-draft/non-prerelease GitHub release, then verifies tag and downloaded archive. CI results are authoritative; do not infer a pass solely from a configured job. Development/test files are not included in the installable package.

Read-only registry investigation identified an AVR-X3900H through TheFab21 and an MC331 controller with 47 entities. The actual receiver was in Stereo, with no AURO parameter entities. No live device commands, integration install/restart, firmware flash or direct network query was performed. See verification and profile docs.

## Executed verification

Candidate run [52151118000](https://github.com/danupshaw/Amp-Advocate/actions/runs/52151118000) passed all four verification jobs after correction of an actual toolbar layout failure caught by the earlier browser run. Final code candidate [52151920892](https://github.com/danupshaw/Amp-Advocate/actions/runs/52151920892) passed all four jobs (53 unit tests, compilation, JavaScript syntax, real HA 2025.12 and 2026.12 lifecycle, and desktop/mobile Chromium). The browser screenshots in the repository are from that successful run. An intervening browser run identified a help-icon accessible-heading regression that was corrected. The final release workflow reruns the full gates on the exact release commit; follow the Actions result for the authoritative final status.

## Remaining grouped validation (separate authorization)

1. After installation, refresh receiver diagnostics in the present mode; compare current source/input mode, volume limit, HDMI output and speaker readouts using the receiver UI. No changes.
2. With a quiet/reversible test session explicitly authorized, set an applicable AURO upmix mode, read preset/strength, test one modest strength adjustment and preset then restore. For native mode, use appropriate native AURO content; do not claim success if the signal is unavailable.
3. Compare monitor output and preset readbacks without changing them. If explicitly approved, recall one known safe preset and restore original settings; HDMI switching requires separate approval because it may interrupt video.
4. Inspect MC331 while already active (no automatic energization), confirm actual source/volume/power evidence, verify a reversible cosmetic LCD or LED setting, and then one bounded listening control only if authorized. Verify state correction and confidence without manufacturing unknown state.
5. Install/upgrade, reopen normal pages and verify iOS companion-app safe areas and actual Marketplace version. Physical amplifier state and hardware readback are distinct from simulated browser and HA tests.

Remaining uncertainty: contextual AURO Telnet support on actual firmware, exact hardware response and Quick Select storage, device-specific model semantics, advanced setup writes from the previous release, actual iOS native dropdown behavior; generic custom metadata is a proposed contract, not automatic arbitrary firmware schema ingestion. No firmware changes. No competing integration installed.

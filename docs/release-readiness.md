# v0.1.0 development candidate — release readiness

This candidate is **not a stable release**. No hardware write was authorized or performed during development.

## Verification
- Offline Python model, protocol, MQTT validation and exact entity targeting tests: 20 passed.
- Python compilation and packaged JS syntax validation: passed.
- Home Assistant integration runtime: not verified. Local HA install failed building a dependency (Python development headers unavailable).
- Desktop/mobile actual browser checks and screenshots: not verified; local Chromium unavailable and browser download blocked by execution network restrictions. CI includes browser test and screenshot artifact.
- Live HA read-only inventory: TheFab21 1.12.0 loaded and configured for Telnet; separate custom MQTT amplifier device present. No raw hardware queries or setters were sent.
- Live command verification: pending separately authorized grouped tests.
- Governing standard: Upshaw HA development standards v1.7.0 reviewed. A distinct centralized security document could not be identified; security conformance is not complete.

## Outstanding work
Complete actual HA setup/unload/migration/permission tests and browser checks first. Validate bridge runtime and receiver discovery without setters. Obtain live reversible tests for selected routine controls and Auro wire mapping. Confirm actual model-specific option/range/context behavior, then expand advanced setup web API and per-channel calibration, input assignments, graphic EQ, HDMI/ARC, zone configuration, actual speaker topology visualization, preset recall safety, and portable mapping import. See capability matrix for detail. Do not enable unverified hardware setters merely to fill a page.

## Proposed hardware validation (requires separate authorization)
1. Read-only refresh of existing powered receiver, compare source, input mode, sound mode, actual speaker state and reported settings with the receiver UI.
2. Verify non-disruptive display brightness and a small reversible tone/surround setting while applicable, restoring prior values. Compare Auro display and raw query response at existing setting; only adjust if approved.
3. Verify bounded volume/mute and source/input-mode independently on the intended receiver; restore originals, do not perform during active listening.
4. Test a separately designated MQTT amplifier with non-energizing state and one reversible already-active control, restoring its original value.
5. Advanced speaker/HDMI/routing configuration requires separate test planning, backups and authorization.

A stable tag and Marketplace publication require successful release verification, not just an archived source tree.

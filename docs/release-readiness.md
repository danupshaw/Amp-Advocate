# v0.1.0 development candidate — release readiness

This candidate is **not a stable release**. No hardware write was authorized or performed during development.

## Verification
- Offline Python model, protocol, MQTT validation and exact entity targeting tests: 40 passed.
- Python compilation and packaged JS syntax validation: passed.
- Home Assistant 2025.12.0 import: passed on CI run 2 after pinning compatible DNS dependencies. Actual lifecycle testing is now configured for 2025.12.0 and 2026.12.3.
- Browser CI found a native event-routing bug in the candidate; fixed by registering delegated listeners. Final browser rerun and screenshots pending.
- Live HA read-only inventory: TheFab21 1.12.0 loaded and configured for Telnet; separate custom MQTT amplifier device present. No raw hardware queries or setters were sent.
- Live command verification: pending separately authorized grouped tests.
- Governing standard: Upshaw HA development standards v1.7.0 reviewed. A distinct centralized security document could not be identified; security conformance is not complete.

## Outstanding work
Complete actual HA setup/unload/migration/permission tests and browser checks first. Validate bridge runtime and receiver discovery without setters. Obtain live reversible tests for selected routine controls and Auro wire mapping. Confirm actual model-specific option/range/context behavior, then validate the implemented setup API HDMI/ARC, EQ and configured speaker calibration mappings. Remaining gaps: physical input assignment and names/visibility setters, amp-layout assignment and restoration, some advanced zone and unadvertised per-input format choices, preset recall and hardware validation. Portable schema import now stages device/topic rebinding; test it against mixed profiles. See capability matrix for detail. Do not enable unverified hardware setters merely to fill a page.

## Proposed hardware validation (requires separate authorization)
1. Read-only refresh of existing powered receiver, compare source, input mode, sound mode, actual speaker state and reported settings with the receiver UI.
2. Verify non-disruptive display brightness and a small reversible tone/surround setting while applicable, restoring prior values. Compare Auro display and raw query response at existing setting; only adjust if approved.
3. Verify bounded volume/mute and source/input-mode independently on the intended receiver; restore originals, do not perform during active listening.
4. Test a separately designated MQTT amplifier with non-energizing state and one reversible already-active control, restoring its original value.
5. Advanced speaker/HDMI/routing configuration requires separate test planning, backups and authorization.

A stable tag and Marketplace publication require successful release verification, not just an archived source tree.

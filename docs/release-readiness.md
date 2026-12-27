# v0.1.0 owner-testing release — verification status

This is a regular numbered owner-testing release, not a public Marketplace catalog submission or a claim of complete live hardware verification. No hardware write was authorized or performed during development.

## Verification
- Offline Python model, protocol, MQTT validation and exact entity targeting tests: 46 passed.
- Python compilation and packaged JS syntax validation: passed.
- Home Assistant 2025.12.0 actual API lifecycle (setup, sidebar, guard, save/reload, migration and removal): passed in CI run 52121460079. HA 2026.12.3 actual API lifecycle passed in CI run 52122134953 after replacing a deprecated registry enumeration API with the supported config-entry-scoped lookup.
- Browser CI desktop/light and mobile/dark navigation, isolation, sensitive confirmation, profile setup and Save: passed in CI run 52121460079; screenshots inspected. Refined layout passed run 52121791096; six inspected screenshots are in the repository. All four jobs passed in run 52122134953. All four jobs also passed in run 52122595017, including reload/scroll restoration, slider preview and single commit, and rapid confirmation cancellation/reopening. The final implementation passed all four jobs in run 52123000355, including 46 offline tests.
- Live HA read-only inventory: TheFab21 1.12.0 loaded and configured for Telnet; separate custom MQTT amplifier device present. No raw hardware queries or setters were sent.
- Live command verification: pending separately authorized grouped tests.
- Governing standard: Upshaw HA development standards v1.7.0 reviewed. A distinct centralized security document could not be identified; security conformance is not complete.

## Outstanding work
HA setup/unload/migration/administrator guard and browser checks have passed. Verify the release workflow and install the numbered release through the custom repository. Validate bridge runtime and receiver discovery without setters. Obtain live reversible tests for selected routine controls and Auro wire mapping. Confirm actual model-specific option/range/context behavior, then validate the implemented setup API HDMI/ARC, EQ and configured speaker calibration mappings. Remaining gaps: physical input assignment and names/visibility setters, amp-layout assignment and restoration, some advanced zone and unadvertised per-input format choices, preset recall and hardware validation. Portable schema import now stages device/topic rebinding; test it against mixed profiles. See capability matrix for detail. Do not enable unverified hardware setters merely to fill a page.

## Proposed hardware validation (requires separate authorization)
1. Read-only refresh of existing powered receiver, compare source, input mode, sound mode, actual speaker state and reported settings with the receiver UI.
2. Verify non-disruptive display brightness and a small reversible tone/surround setting while applicable, restoring prior values. Compare Auro display and raw query response at existing setting; only adjust if approved.
3. Verify bounded volume/mute and source/input-mode independently on the intended receiver; restore originals, do not perform during active listening.
4. Test a separately designated MQTT amplifier with non-energizing state and one reversible already-active control, restoring its original value.
5. Advanced speaker/HDMI/routing configuration requires separate test planning, backups and authorization.

The owner-testing tag and GitHub Release are regular numbered releases per the governing standards. The actual installed Marketplace version, update dialog and hardware verification remain pending until the owner installs and authorizes the relevant checks.

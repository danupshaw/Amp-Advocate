## v0.2.0 — Amplifier interoperability and usability

- Expanded, capability-driven Overview with optional, independent Home Assistant media-player pairing; source selection appears on Overview and Remote.
- Confirmed/potential/advanced discovery, automatic MC331 controller mapping, operation, automation and display sections, and separate feedback mapping.
- Remote reorganized around receiver zones, navigation, source, bounded volume, sound categories, HDMI output and guarded Quick Select recall.
- Auro-Matic preset, strength and native AURO-3D mode are distinct conditional receiver controls. Strength uses the advertised 0–15 range, not the older library validator.
- Advanced Diagnostics consolidates evidence, missing optional responses and refresh controls; settings, accessible help, stable interaction, scroll and save feedback have been revised.
- New application volume limits use a reported hardware limit when available, otherwise 100%; existing limits are preserved. No change to hardware volume or amplifier configuration is made on enrollment or upgrade.

This regular numbered release is intended for owner testing via a custom Marketplace repository link, not submission to the public Marketplace catalog. Live write verification has not been performed. Review the capability matrix and release-readiness guide before using hardware controls.


# Changelog

## 0.1.0 — 2026-12-27 (owner testing)

- Multi-amplifier integration and panel; Denon/Marantz via TheFab21 and custom MQTT entity/topic adapters.
- Capability-driven controls and pages, receiver discovery, bounded protocol and state verification, scoped safety confirmations.
- Crescendo-derived design assets, original Amp Advocate mascot, responsive theme and navigation.
- Configuration management and diagnostic exports; offline regression tests.
- Approved light/dark branding, guided MQTT profile editor and portable rebinding, bounded setup API for HDMI and EQ, configured-speaker calibration, refreshed browser and HA verification.
- 46 offline tests and both Home Assistant lifecycle/browser checks passed. Live equipment readback and installed Marketplace verification remain pending. See release readiness.

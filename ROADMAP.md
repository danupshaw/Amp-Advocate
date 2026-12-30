# Development roadmap

v0.2.0 is a regular owner-testing release, not a public Marketplace listing. The [verification guide](docs/v0.2.0-verification.md) and [release readiness](docs/release-readiness-v0.2.0.md) identify required hardware validation. The following work is conditional on documented support, actual devices and owner authorization; it is not a claim of currently implemented functionality.

## Verification and hardening
- Validate receiver firmware responses, AURO parameter context, HDMI monitor routing, Quick Select and volume ceiling against physical hardware without disturbing calibration.
- Complete installed MC331 feedback verification, including standby, source detection, bounded increments and firmware confidence. Exercise safe reversible controls only in an authorized session.
- Validate installed upgrade and the native Home Assistant companion app's safe areas, keyboard and suspension/resumption.
- Review further model-specific manual explanations and parameter dependencies.

## Amplifier families
- Extend the adapter/profile registry to additional Denon/Marantz versions following upstream compatibility review.
- Implement a verified Pioneer profile when its firmware and entity contract exist; support manually mapped entities in the interim.
- Define and validate an opt-in machine-readable capability schema for future amplifier firmware; retain compatibility with existing MC331 devices.
- Extend mappings for incremental, explicit command/feedback, action-only and unusual native-unit devices when their semantics and safety limits are known.

## v0.3.0 follow-up

- Verify physical iOS companion-app behavior and live receiver/MC331 operations under explicit authorization.
- Extend documented provider identity aliases only with reliable registry evidence; retain distinct unknown entities.
- Compare more actual device artwork and transport permutations after owner testing.

## v0.4.0 follow-up

- Verify the rendered pending indicator and safe-area spacing on a physical iOS Home Assistant companion app.
- Verify actual device artwork proxy delivery and approved individual hardware commands.
- Port the shared artwork hierarchy and compact artwork grid refinement into Crescendo through its separate release workflow; preserve secure historical artwork caching there.


## v0.4.1 follow-up

- Obtain actual receiver readbacks in existing PCM AURO listening and native AURO contexts; verify the three AURO mappings with approved reversible writes before claiming hardware validation.
- Confirm supplementary Dolby/DTS/IMAX parameter applicability on additional models and exact firmware versions.
- Verify Marketplace installed version and physical iOS rendering independently of automated browser/lifecycle checks.

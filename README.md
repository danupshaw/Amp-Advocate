# Amp Advocate

<img src="custom_components/amp_advocate/brand/icon.png" width="128" alt="Amp Advocate fox">

**Your amplifier control center.**

Amp Advocate is a local Home Assistant custom integration for managing individual amplifiers and AV receivers through one capability-aware application. It is not a media player replacement or a whole-home music controller.

## v0.3.0 — Integrated amplifier and media controls

- Crescendo-derived expanded amplifier card, compact secondary player and expanded secondary-player dialog, with standalone media controls, artwork appearances, volume and mute controls, and supported playback functions.
- Secondary media player selection moved to the amplifier editor in Settings. Existing associations remain intact; selections identify the exact integration entity, with explicit group and alternative-integration labels.
- Immediate control-specific pending feedback and distinct reported, dispatched, failed and unverified outcomes. Longer MC331 startup verification waits for actual feedback, not elapsed time.
- Floating save feedback no longer changes toolbar dimensions; compact safe-area-aware Save/Discard toolbar; ordinary help icons removed.
- Existing receiver, speaker, equalization, remote, discovery, MQTT, configuration and diagnostic features retained.

This regular numbered release is for owner testing through the custom repository link, not submission to the public Marketplace catalog. Live hardware writes and installation on a physical Home Assistant instance require separate verification. See the v0.3.0 verification guide before testing hardware.

See [v0.3.0 design and verification](docs/v0.3.0-verification.md) and [v0.2.0 capability findings](docs/v0.2.0-verification.md).

## Features

- Separate amplifier selection and per-amplifier pages, with saved navigation and responsive light/dark appearance.
- Denon and Marantz discovery via the existing [TheFab21 integration](https://github.com/TheFab21/ha-denon-marantz-avr); no duplicate media players or Telnet connections.
- Explicit enrollment of MQTT-discovered devices and declarative plain-text/JSON topic profiles using Home Assistant MQTT.
- Entity-backed controls, contextual capability detection, bounded supplemental receiver queries, state readback and sensitive-operation confirmations.
- Local configuration backups, portable schema export and guided rebinding, and sanitized diagnostic exports.
- Advanced HDMI setup, graphic equalizer and configured speaker calibration (device-reported options and safeguards).

The [capability matrix](docs/capabilities.md) differentiates implemented, conditional, read-only and outstanding capabilities. A reported capability is not a guarantee that a particular model supports writing it.

## Installation

Requires Home Assistant 2025.12 or newer. Administrator access is required.

1. Open **Settings → Marketplace → Add from link** (or HACS → Custom repositories).
2. Add `https://github.com/danupshaw/Amp-Advocate` with type **Integration**.
3. Open Amp Advocate and download the regular release **v0.3.0**.
4. Restart Home Assistant, then add Amp Advocate under **Settings → Devices & services → Add integration**.
5. Open its sidebar panel and use **Settings → Amplifier Manager** to explicitly enroll a compatible device. No amplifier is energized during startup or discovery.

For manual installation, extract the integration ZIP from the GitHub release into the Home Assistant configuration directory (it contains `custom_components/amp_advocate`), then continue at step 4.

For Denon/Marantz, install and configure TheFab21 separately first. The supplemental shared receiver bridge targets its reviewed 1.12.0 runtime contract; other versions fall back to entity-backed controls. MQTT-only installations do not require TheFab21. For raw topic profiles, configure HA MQTT before adding a profile.

Use the tagged release, not a branch or commit, for normal Marketplace updates. The owner-testing release is installable but live hardware and installed-version verification remain open.

## Upgrade from v0.2.0

Back up local configuration, install the numbered update and restart Home Assistant. Existing amplifier profiles, exact media-player associations, limits and preferences are retained. The old paired-player selector has moved into Settings → the selected amplifier → Secondary media player. Select None to remove the card; choose a specific integration entity to change it. Save normally. Appearance is Classic by default; choose an artwork style per amplifier. No device commands are sent on upgrade.

## Upgrade from v0.1.0

Back up local settings before updating. Select the numbered update in Marketplace, install it, and restart Home Assistant when prompted. Existing bindings and explicit volume ceilings are preserved; legacy Inputs/Sources preferences map to Overview and Diagnostics maps to Amplifier settings. A recognized MC331 with an empty mapping receives its firmware-backed controls on startup. If a manually mapped device already has controls, its entry is preserved. A legacy 65% value may be intentional, so review it in Settings instead of silently replacing it. Pairing defaults to None.

## Screenshots

Actual v0.3.0 Chromium captures from the packaged panel with fictional profiles, not live hardware:

| Desktop · light | Mobile · dark |
|---|---|
| [Integrated Overview](docs/screenshots/v0.3.0/desktop.jpg) | [Integrated Overview](docs/screenshots/v0.3.0/mobile.jpg) |
| [Crescendo component comparison](docs/screenshots/v0.3.0/desktop-crescendo-comparison.jpg) | [Crescendo component comparison](docs/screenshots/v0.3.0/mobile-crescendo-comparison.jpg) |
| [Full desktop and mobile test artifact](https://github.com/danupshaw/Amp-Advocate/actions/runs/52160343710) | [Secondary card](docs/screenshots/v0.3.0/mobile-secondary.jpg) · [Expanded player](docs/screenshots/v0.3.0/mobile-popup.jpg) · [Settings toolbar](docs/screenshots/v0.3.0/mobile-settings.jpg) |

## Documentation

- [Capability matrix](docs/capabilities.md)
- [MQTT profiles](docs/mqtt-profiles.md)
- [Adapter development](docs/adapters.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security](SECURITY.md)
- [v0.3.0 design and verification](docs/v0.3.0-verification.md)
- [Previous release readiness](docs/release-readiness-v0.2.0.md)
- [MC331 profile and future firmware metadata](docs/amplifier-profiles.md)
- [AURO, HDMI and verification evidence](docs/v0.2.0-verification.md)
- [Tooltip coverage](docs/tooltip-audit.md)
- [Changelog](CHANGELOG.md)
- [Development roadmap](ROADMAP.md)

## Credits and license

MIT. Thanks to TheFab21, the denonavr maintainers, LaserGuruGuy's protocol research, Crescendo's visual design, Lucide and the Playwrite font project. See [third-party notices](NOTICE.md). Amp Advocate is an independent project, not endorsed by amplifier manufacturers or Home Assistant.

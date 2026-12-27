# Troubleshooting

- No amplifiers: open Settings and explicitly enroll a discovered compatible device. An arbitrary HA media player is not treated as an amplifier.
- Denon/Marantz unavailable: verify the existing TheFab21 integration is loaded, its registered device is enabled, and the receiver is reachable. The shared supplemental bridge is limited to the reviewed version and healthy Telnet connection. Do not install a second AVR integration.
- Missing controls: refresh capabilities while the selected amplifier is already active. Sound mode, configured zones and incoming signal may change available controls. Unknown or unverified features are not exposed as writable.
- MQTT controls disabled: verify HA MQTT, topic namespace, exact payload types, non-retained fresh state, availability and context. No write is attempted when state is stale.
- Unconfirmed command: inspect the actual amplifier state; do not blindly repeat a command. Some upstream entities may be optimistic.
- Settings conflict: reload the configuration and reapply the intended changes.
- Removal: remove an amplifier from Amp Advocate without affecting the underlying integration. Uninstalling Amp Advocate removes its panel and its own settings.
- Diagnostics: export a sanitized report; review before posting publicly. Do not attach private local configuration backups.

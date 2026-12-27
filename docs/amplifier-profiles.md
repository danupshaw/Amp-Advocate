# Amplifier profiles and registry mapping

The initial recognized profile is `mc331-v1` for Fosi MC331 / ESP32-S3 controllers. Recognition requires a model/firmware indication plus matching original registry names, domains and stable unique-ID suffixes for explicit power, absolute volume and source. Entity names may be renamed locally. No particular device ID, entity ID, topic, broker, or IP address is required. Recognition never sends commands.

The default discovery filter is Confirmed. Potential adds devices with several plausible capabilities; a volume-only device is not sufficient. Advanced deliberately lists unclassified MQTT devices by physical device. Already enrolled devices are retained for editing but excluded from additions. For a known MC331, enrollment fills the profile automatically; use the mapping editor to include or remove additional registered entities. Unrecognized devices can be mapped manually or use a scoped MQTT profile.

| Role | Registry domain | Firmware unique-ID suffix / original label | Behavior |
|---|---|---|---|
| Power | switch + sensor | power / power_evidence | Explicit ON/OFF. Display and readback from evidence sensor, not pending switch state. Disabled if evidence or remote enable is unreliable. |
| Live volume | number | volume_percent | 0–100 command; firmware rounds to 32 detents, confidence may make state unknown. App limit bounds attainable levels. |
| Mute | switch | mute | Native feedback; unavailable in unsupported contexts. |
| Source | select + sensor | select_input / audio_input | Actual input is read from evidence, not requested source. Options come from select entity. |
| Next input | button | next_source_diag | One-shot, no completion claim. |
| Trigger | sensor | wiim_trigger | Read only. |
| Automation | sensor, select | power_automation, wiim_default | State readout and next trigger default; confirmation. |
| Timers | sensors, text | auto_off_timer, manual_session_timer, wrap_duration_text | Read countdowns; duration validated in minutes, 15–10080 step 15, transmitted as canonical duration text. Setting affects an active session. |
| Startup volume | select, number | volume_default_behavior, volume_default_value | Inherit/Choose; bounded configured startup target, not live volume. |
| Display | number, selects | screen_brightness, window_theme, window_time | Brightness, Auto/Day/Night, time format. |
| Indicators | switches | led_onboard, led_button | Cosmetic enabling/disabling, no alteration of firmware logic. |
| Correction | select | mode_correction | Sensitive manual state correction, not equivalent to changing the physical source. |
| Operational evidence | sensors/binary sensors | power, ADC, ACP, USB, source navigation, volume confidence, uptime and fault roles | Read-only diagnostic values. No invented confidence or state. |
| Restart | button | restart_esp32 | Not automatically mapped; restart can affect calibration and operation. |

The profile was derived from actual registry metadata and the corresponding v28.39/v3.0.0 firmware implementation, including its network discovery and duration helper. No firmware flash or hardware command was performed. The installed registry contained 47 entries, of which 46 are mapped (the restart button is excluded). Live controls must still be exercised under authorization.

## Proposed firmware metadata contract (schema 1)

For future firmware, publish stable manufacturer, model, serial/device identifier, firmware version, an explicit amplifier profile ID and schema version. A capabilities document should describe each stable role, kind, read-only/writable status, units, options/range/step, state semantics (physical, requested, inferred, unavailable), availability conditions, command semantics (absolute, explicit on/off, incremental, momentary), feedback and safety restrictions. Expose normal Home Assistant entities with a stable unique ID and original names, and keep requested state separate from verified state. Do not enable hardware output on discovery or startup. Embedded metadata is a proposed interoperable specification, not an unrestricted network command schema; a future adapter can validate it and map known roles. Existing MC331 firmware requires no update. Pioneer and new profiles require their own verified metadata or manual mappings; no Pioneer-specific control contract was available for this release.

Portable exports omit local IDs, raw feedback bindings and command topics. Rebind local entities explicitly. Optional media-player pairing is local and is not exported to a portable profile.

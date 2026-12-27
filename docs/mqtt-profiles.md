# MQTT amplifier profiles

First try enrollment of a discovered MQTT device and explicitly select its relevant entities. Alternatively, use a custom declarative topic profile in Amplifier Manager. HA MQTT handles subscriptions and publication; no broker credentials belong in a profile.

Example (fictional topic names):
```json
{
  "namespace": "audio/example",
  "availability_topic": "audio/example/availability",
  "available_payload": "online",
  "stale_after": 120,
  "controls": [
    {"id":"power","label":"Power","page":"Overview","kind":"toggle","state_topic":"audio/example/power/state","command_topic":"audio/example/power/set","true_payload":"ON","false_payload":"OFF","risk":"routine"},
    {"id":"volume","label":"Volume","page":"Overview","kind":"number","state_topic":"audio/example/volume/state","command_topic":"audio/example/volume/set","state_key":"value","command_key":"value","minimum":0,"maximum":50,"step":1,"unit":"%","risk":"routine","when":{"id":"power","equals":true}},
    {"id":"temperature","label":"Temperature","page":"Diagnostics","kind":"readout","state_topic":"audio/example/temperature"}
  ]
}
```

- Kinds: toggle, number, select, readout. A command topic provides optional write access. A select has an explicit list of options.
- All topics must be exact descendants of a dedicated non-overlapping namespace (a single root such as `example-amp` or a hierarchy such as `audio/example`). Home Assistant discovery and Zigbee2MQTT roots are forbidden. State/command topics must not overlap; command topics must be unique. No wildcard subscriptions.
- Optional simple JSON keys select a state field or wrap a command. Number mappings use `display = wire * scale + offset`. No executable templates.
- Numeric bounds must be specified, including step; choose a safe usable range for the hardware.
- Use sensitive risk and a consequence for controls that alter output routing or hardware configuration.
- `when` gates a control on a fresh report from another control.
- Retained state can be displayed, but commands require a fresh non-retained state. Publish regular state and, when configured, availability. Send a fresh matching report after each accepted command; otherwise the command remains unconfirmed.
- No command is published on discovery, startup, configuration save or import.

Local backups contain connection mappings and should remain private. Portable exports omit bindings, which must be configured on the destination; the import UI stages each profile and prompts for local device or topic rebinding before Save. Use the structured control editor or advanced JSON; imported controls retain presentation and declared ranges without carrying local topic bindings.

# Tooltip coverage audit

The central help catalog in frontend/help.js supplies specific explanations for shared everyday controls, Denon surround modes, AURO parameters, Audyssey and Speaker Preset, HDMI and receiver parameters, pairing, discovery, diagnostics, profile mapping and application settings. Dynamic controls each have an information button and contextual fallback based on their actual type, evidence and risk; model-specific unknown semantics are explicitly referred to the device manual rather than invented. The MC331 firmware mapping includes role-specific explanations. Info buttons open a keyboard-accessible dismissible modal, support tapping, avoid hover dependency and survive refresh. The advanced diagnostic view provides the raw evidence separately.

| Surface | Coverage / source |
|---|---|
| Overview, Remote | Source/input distinction, mode, volume, mute, power, zone, pairing, recall, monitor output; Denon manual or app contract |
| Sound, Equalization | Surround parameters, AURO preset/strength/native mode, Audyssey, LFC/containment, tone, graphic EQ; Denon manual |
| Speakers | Preset contents, signal vs output, source trims vs calibration, configured speaker distances/crossovers/levels; manual and model context |
| Video | HDMI output and setup consequences, signal-format and HDCP restrictions; manual and setup API |
| MC331 / Automation / Display | Firmware role description and confidence/safety contract |
| Settings | Device selection, discovery filters, appearance, volume ceilings, default page, advanced functions, local/portable backups, mappings and settings persistence |
| Diagnostic candidates | Query purpose, unknown vs unsupported, evidence and refresh behavior; implementation |
| Custom mapping | Generic factual type, configured bounds/options, safety and verification; manufacturer-specific semantics cannot be supplied for arbitrary user definitions |

The catalog is not a comprehensive translation of every Denon/Marantz manual. Unrecognized manufacturer-specific sensor labels, newly mapped controls and model-specific restrictions beyond the X3900H reference have a truthful generic fallback. See the linked manual and capability documentation. Do not treat fallback coverage as manufacturer-specific verification.

## v0.3.0 placement refinement

Ordinary power, master volume, mute, input source, player transport, amplifier/page selection and save/discard use accessible names without visible help icons. Retain explanatory help for state confidence, correction, Speaker Preset, LFC, AURO, discovery, advanced controls, maximum volume and secondary media configuration.

v0.4.0: Remote navigation is self-explanatory; removed the orphaned navigation help icon. Quick Select retains its explanation and safety context; unavailable receiver settings remain scoped to their control. Ordinary pending feedback and toolbar buttons require no additional tooltip.

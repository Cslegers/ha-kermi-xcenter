# Kermi x-center for Home Assistant

> ### This is not an official Kermi integration
>
> An independent, community-built project. It is **not affiliated with, endorsed
> by, or supported by Kermi GmbH**, and Kermi provides no support for it. Do not
> raise problems with it to Kermi — [open an issue here](https://github.com/Cslegers/ha-kermi-xcenter/issues)
> instead. It writes to a heat pump; use it at your own risk.

A Home Assistant integration for Kermi x-center heat pump controllers, over
local Modbus TCP. No cloud, no account, no polling of anything but your own
controller.

Install it through HACS (the Marketplace in Home Assistant 2026.11 and newer), and
report problems here.

> **Requires Home Assistant 2026.9.0 or newer.** It is built on the shared
> Modbus connections the `modbus` integration began handing out in 2026.9.0.

## What you get

The integration discovers which Modbus modules your installation actually has
and creates a device for each one.

- **Heat pump** — outdoor, source inlet/outlet, flow and return temperatures;
  flow rate; coefficient of performance overall and per mode; thermal and
  electrical power; compressor, fan and storage pump run times; run state; and
  an alarm binary sensor.
- **Heating storage / hot water storage** — store and tank temperatures, a
  `water_heater` entity for hot water (including the one-shot charge as the
  high-demand mode), a `climate` entity for the heating circuit, and the
  heating curve thresholds as `number` entities.
- **Photovoltaic feed-in** — a `number` entity you write your solar surplus to.

Entities that are noisy or rarely wanted are created disabled; enable them from
the device page.

Every storage module reports a hot water block and a heating circuit block,
whether it uses them or not. Hot water entities appear only on the module whose
tank reports a temperature, and heating circuit entities only on the module
whose circuit does; an unused block reads 0 °C.

Entity names follow Home Assistant's language (English and German). Changing
the language renames what is shown, never an entity ID.

## Photovoltaic surplus

If Kermi has enabled the feed-in register for your installation, you get a
`number.photovoltaic_feed_in_photovoltaic_surplus` entity. Write your inverter's
current surplus to it and the controller modulates the heat pump against it.
The entity is in **whole watts**: set it to 3500 to offer 3500 W.

```yaml
automation:
  - alias: Send solar surplus to the heat pump
    triggers:
      - trigger: state
        entity_id: sensor.inverter_surplus_power
    actions:
      - action: number.set_value
        target:
          entity_id: number.photovoltaic_feed_in_photovoltaic_surplus
        data:
          value: "{{ [states('sensor.inverter_surplus_power') | int(0), 0] | max }}"
```

The heat pump's own photovoltaic target temperatures are exposed as `number`
entities too, so an automation can raise the hot water target while the sun is
out.

> **The feed-in register is undocumented.** It appears in no Kermi document.
> Kermi enables the excess-solar function per installation and tells you the
> address it lives on — see [Before you install](#before-you-install). If it has
> not been enabled for you, the entity simply does not appear.

The heat pump can take **10 to 20 minutes** to enter or leave PV mode, so a
change in surplus does not show up straight away. The delay is set in the Kermi
portal under "Verdichter modulation (PV)".

### Diagnosing photovoltaic modulation

Register 301 on the heat pump (`pv_modulation.power`, shown as the
*Photovoltaic modulation power* sensor) can mirror the feed-in value. On one
installation it mirrored the value in whole watts, then stopped following it
for reasons not yet understood. These entities make that testable and visible.
They do not fix it.

- **Photovoltaic modulation power target** is a `number` entity that writes
  register 301 directly. It is disabled by default and is meant for manual
  testing; nothing writes to it automatically, and the surplus entity above
  still writes only to the feed-in register. Reports of its scaling vary: one
  installation mirrors whole watts, while evcc users report writing W x 10. The
  entity sends the number you enter unchanged, so check what your own
  installation expects first. Whether the feed-in register replaces register
  301 is not established.
- **Photovoltaic feed-in mismatch** is a diagnostic `binary_sensor` that turns
  on when the feed-in value and register 301 have differed by more than 100 W
  for over 30 minutes without either value changing. It is created only when
  both the heat pump and the feed-in module are present. Any change to either
  value restarts the 30 minutes, so a surplus that keeps moving will not trigger
  it, and the timer also restarts with Home Assistant. It compares the two as
  whole watts, so it also turns on where register 301 uses another scaling.
- **Partial poll failures** are now logged. A sub-system that stops answering
  logs one warning, and one info message when it recovers, rather than a line
  on every poll.

## Before you install

**Kermi has to switch two things on for you, and they are separate requests.**

1. **The Modbus interface itself.** Kermi's own integration guide states that
   release and configuration of the interface is done by the manufacturer.
   Without this, nothing here responds at all.
2. **The excess-solar / PV modulation function.** Enabling Modbus does *not*
   enable this. It is a separate feature, released per installation, and it is
   what makes the photovoltaic feed-in address exist. Ask for it explicitly if
   you want to send solar surplus to the heat pump.

Everything except the photovoltaic surplus entity works with only the first.
If you have Modbus but not the second, the integration still sets up — the
feed-in device simply does not appear.

You also need interface module firmware v1.6.1.66 or later.

Give the interface module a static IP address, or at least a DHCP reservation —
its address can otherwise move after a power cut and the integration will stop
finding it.

## Installation

### HACS

1. In HACS, add `https://github.com/Cslegers/ha-kermi-xcenter` as a custom
   repository of type *Integration*.
2. Install **Kermi x-center**, then restart Home Assistant.
3. Go to *Settings → Devices & Services → Add Integration* and search for
   **Kermi x-center**.

### Manual

Copy `custom_components/kermi_xcenter` into your `config/custom_components`
directory and restart Home Assistant.

## Configuration

The integration asks for the interface module's host and port, plus the Modbus
device addresses. The defaults are the ones Kermi ships:

| Module | Device address |
| --- | --- |
| Heat pump | 40 |
| Storage system module, heating | 50 |
| Storage system module, hot water | 51 |
| Heating circuit / universal module | 30 |
| Photovoltaic surplus feed-in | 2 |

Only the heat pump has to answer. Anything else that does not respond is
treated as not fitted and skipped, so leaving the defaults alone is normally
right — change one only if your installer did.

### Web interface (optional)

A few values are not on Modbus at all: the heating mode, the fixed setpoint, the
points of the heating curve, the mixer position, the compressor block reason,
the charging circuit pressure, the controller's alarm level, and power with two
decimals instead of one. To read them, open the integration's **Configure**
dialog, switch on the web interface and enter the password of the x-center's
web page (the one you log in with in a browser).

- The password is checked before it is stored and stays in the config entry;
  it is never logged. Switching the web part off forgets it.
- The web page is read every 30 seconds for its basic values. The further values
  and the settings are read every 5 minutes, those of the fresh water station
  every 10, to spare the controller; values whose entity is disabled are not read.
  A change made from Home Assistant shows at once. Nothing is written unless you
  [allow it](#changing-settings-optional), and the firmware update page is never
  touched.
- **Electrical power (high resolution)**, **thermal power (high resolution)**
  and **COP (high resolution)** are their own sensors on the heat pump, in kW
  with two decimals; the COP is unavailable below 0.2 kW electrical. The
  Modbus power and COP sensors stay as they are.
- Further values are looked up in the list of datapoints your controller
  offers, and appear only if it has them: defrosting, compressor starts,
  requested power, heating element power, Smart Grid state, the refrigerant
  circuit (disabled by default).
- **Read the fresh water station** (off by default) adds a fresh water station as its
  own device. On the one x-center tried, reading it was followed by short alarms saying
  that the outdoor temperature sensor is offline. If you switch it on, check the alarm
  history on the x-center's web page after a day.
  How many there are can depend on the access level of the password.
- **Energy history**: the x-center stores electricity and heat per hour since it
  was commissioned. All of it is copied into Home Assistant's long-term statistics
  at the first start, which can take a few minutes, and kept up to date from then
  on. These are statistics, not entities: find "Heat pump electricity" and the
  like under Settings → Dashboards → Energy, as individual devices, or in a
  statistics graph card. They cover the heat pump only, not the heating element.
- The **high-resolution power** option (off by default) additionally makes the
  existing Modbus power sensors show the web values, falling back to Modbus
  whenever the web page cannot be read. Their entity IDs and history stay.
- A system pressure of 0 bar is shown as unknown: controllers without the
  pressure input report 0. The pressure sensor starts disabled.
- The diagnostics download (device page → ⋮ → Download diagnostics) lists the
  raw web values, with the password removed, to explain an `unknown` value.
- A wrong password raises a repair issue; an unreachable web page is logged.
  Either way the Modbus entities keep working.

### Changing settings (optional)

**Allow changing settings** in the same dialog is off by default. Switched on, it
adds these, where your controller offers them and your password may change them:

| Entity | Range or options |
| --- | --- |
| At home (switch) | on, off |
| Whisper mode (switch) | on, off |
| Tap water temperature ¹ | 30–60 °C; the controller would take 90 °C |
| Circulation mode ¹ | on demand, by temperature, continuous, off |
| Minimum circulation temperature ¹ | 15–60 °C |
| Eco offset, Comfort offset | −10 to +10 K |
| Normal offset, Custom offset | −10 to +10 K |
| Circulation switch-off hysteresis ¹ | 1–15 K |
| Tapping support (switch) ¹ | on, off |
| Photovoltaic modulation allowed (switch) | on, off |
| Photovoltaic switch-on power | 500–20,000 W of surplus |
| External heat generator photovoltaic operation (switch) | on, off; for heating and for hot water |
| External heat generator photovoltaic setpoint | 20–60 °C for heating, 30–60 °C for hot water |

These are disabled by default, because they can stop the heating or are usually
the installer's choice. Enable the ones you need on the device page:

| Entity | Range or options |
| --- | --- |
| Heating mode selection | curve, fixed, off |
| Fixed heating setpoint selection, fixed cooling setpoint selection | 15–55 °C, 15–30 °C |
| Heating allowed, cooling allowed, hot water allowed (switches) | on, off |
| Setpoint during a fault | 10–55 °C for heating, 10–60 °C for hot water |
| External heat generator comfort mode, during a fault (switches) | on, off; for heating and for hot water |
| Cooling offsets: Eco, Normal, Comfort, Custom | −10 to +10 K |
| Storage layering (switch) ¹ | on, off |
| Reset alarm, reset warning (buttons) | |

¹ Only with **Read the fresh water station** switched on.

- Nothing else can be written through the web interface. Each change is read back,
  and fails with an error if the controller did not take it.
- **The x-center's own scenes set some of the same values**, typically the tap water
  temperature and the circulation mode at certain times of day. Expect a scene to
  replace your value. Do not let an automation fight it: change the scene instead.
- *At home* off makes the scene "in absence" apply, if yours has one.
- *Heating mode selection* can stop the heating, so enable it only if you need it.
  *Fixed* is refused while no fixed setpoint is set.
- The ranges are narrower than what the controller takes. A value set outside them
  on the controller is still shown.
- *Reset alarm* does not repair anything. Look up the cause first.

### Settings over Modbus

These need no web interface and no option:

- **External heat generator heating mode selection** and **hot water mode
  selection**: auto, heat pump only, both, secondary generator only. The last two
  can use far more electricity if yours is a heating element.
- **Heating circuit operating type selection** (disabled by default): auto or off.
  Kermi's guide calls the second value "Heizen" for this module, the x-center's own
  web interface calls it "off". It has not been tried, so watch the heating circuit
  if you use it.

## How this repository is built

The integration lives here, in `custom_components/kermi_xcenter`. Talking to the
controller is left to a library of its own,
[`kermi-xcenter-modbus`](https://github.com/Cslegers/kermi-xcenter-modbus), which
is bundled in `vendor/` so this installs through HACS without waiting on a PyPI
release. Change the library there, then re-run `scripts/vendor_sync` here; CI
fails if the bundled copy differs.

- **It does not own its Modbus connection.** It asks Home Assistant's `modbus`
  integration for one unit per module address; those share a single connection,
  which is closed when the last one goes.
- **Modules are discovered, not assumed.** Each is probed at setup, and an absent
  one gets no device. Only the heat pump is required; the others are linked to it.
- **Texts** are in `translations/en.json` and `translations/de.json`. Both need the
  same keys; a test checks it.
- **The version** is in `manifest.json`.

## Development

```bash
scripts/setup     # install Home Assistant and the dev dependencies
scripts/develop   # run Home Assistant with this integration loaded
scripts/lint      # ruff
pytest            # the tests, against a simulated controller
```

## Icon

HACS shows no icon for this integration yet. Icons are not set from this
repository — they come from [home-assistant/brands](https://github.com/home-assistant/brands),
which needs a pull request adding `custom_integrations/kermi_xcenter/icon.png`
(256×256, transparent background) and optionally `logo.png`. Until then HACS
falls back to a placeholder; `.github/workflows/validate.yml` passes
`ignore: brands` so validation still succeeds.

## Credits and licence

Apache License 2.0 — see [LICENSE](LICENSE).

This project reuses substantial material from other projects. See
[NOTICE.md](NOTICE.md) for the full list and their licence terms. In summary:

- Repository scaffolding — CI workflows, dev container, lint config, helper
  scripts, issue templates — is copied from
  [ludeeus/integration_blueprint](https://github.com/ludeeus/integration_blueprint)
  (MIT, © Joakim Sørensen), mostly verbatim.
- The integration's structure follows the `trovis557x` integration on the
  [trovis557x-integration](https://github.com/home-assistant/core/tree/trovis557x-integration/homeassistant/components/trovis557x)
  branch of home-assistant/core (Apache-2.0).
- The device library is
  [Cslegers/kermi-xcenter-modbus](https://github.com/Cslegers/kermi-xcenter-modbus),
  built on [`modbus-connection`](https://github.com/home-assistant-libs/modbus-connection).
- Register numbers, names, ranges and defaults come from Kermi's
  *Kurzanleitung – Einbindung in externe Systeme* (D00028482/05-2024).


# Changelog

## 0.4.0 — 22 Dec 2026

Only for installations with the web interface switched on. Nothing is written
through the web interface unless you allow it. Of the new settings, only the
minimum circulation temperature, photovoltaic modulation and its switch-on power have
been changed on a real x-center so far.

### Added

- **Settings of the web interface**, behind a new option that is off by default: at
  home, whisper mode, tap water temperature, circulation mode and minimum
  temperature, Eco and Comfort offsets, and (disabled by default) the heating mode.
  Limited to this list and to safe ranges; every change is read back. See the README
  on how they interact with the x-center's scenes.
- **More settings behind the same option**: photovoltaic modulation and its switch-on
  power, photovoltaic operation and setpoints of the external heat generator, the
  Normal and Custom offsets, circulation hysteresis and tapping support. Disabled by
  default: heating, cooling and hot water on or off, fixed setpoints, setpoints during
  a fault, cooling offsets, further external heat generator settings, storage layering
  and buttons to reset alarms and warnings.
- **Settings over Modbus**: how the external heat generator may be used for heating
  and for hot water, and (disabled by default) the heating circuit's operating type.
  Not tried on a real x-center either.
- **Stored energy as long-term statistics**: electricity and heat per hour, in
  total and for heating, hot water, cooling and photovoltaics, back to when the
  x-center was commissioned. Pick them in the energy dashboard. New hours follow
  about ten minutes after they end. Unused ones, such as cooling, are not created.
- New values from the web interface, each created only where the controller
  lists it: defrosting, warning, requested power, electrical power from
  photovoltaics, compressor starts (total and last 24 hours), heating element
  power, Smart Grid state and the SG Ready inputs.
- A **fresh water station** device, where one is fitted, behind an option of its own:
  heat delivered in kWh, tapping power, flow, hot water and circulation temperatures,
  pumps, and its settings (tap water, circulation, tapping support, storage layering).
  Off by default: on the one x-center tried, reading it was followed by short alarms
  about the outdoor sensor.
- Disabled by default: the refrigerant circuit (suction and hot gas, oil,
  evaporation, condensation and further temperatures, low and high pressure),
  required fan speed, charging pump output, pump run times, S0 meter power.
- The diagnostics download now lists every datapoint the controller's web
  interface offers (`web.catalogue`), with current values, and names those the
  integration reads that this controller does not list. Read-only. The list
  itself is fetched once at startup; the values of all datapoints are read only
  for the download. Serial numbers, network settings and the like are listed
  without a value, and the update page is not read.

### Changed

- The integration is now developed in this repository; the separate
  `kermi-xcenter-core` repository is no longer used.
- **The new values and settings are read every 5 minutes, those of the fresh water
  station every 10**, one device at a time, and not at all while their entity is
  disabled. Read every 30 seconds, they appeared to make an x-center report its outdoor
  sensor as offline for moments at a time. A value that fails to come is kept for up to
  three readings. A change made from Home Assistant shows at once.

### Fixed

- The heating circuit's operating type sensor shows *Off* instead of *Heating* for its
  second value, as the x-center's web interface does. Its state in automations is
  still `heating`.
- The outdoor temperature for the season changeover is shown with one decimal.
- **Compressor block reason** stayed unknown on the x-change dynamic pro, which
  reports its reasons as separate flags. They are now combined into this sensor,
  with new states such as minimum standstill and waiting after defrosting.
  Reasons that concern cooling only are left out.

## 0.3.0 (v1.1) — 21 Dec 2026

Fixes from the review of v1 on a live installation. Nothing in this release
writes to the heat pump.

### Added

- **Electrical power (high resolution)** and **thermal power (high resolution)**
  as their own sensors (kW, two decimals, from the web interface), plus the
  per-mode values as disabled diagnostics. The Modbus power sensors are
  unchanged.
- **COP (high resolution)**: web thermal over web electrical power, unavailable
  below 0.2 kW electrical. The Modbus COP is unchanged.
- A diagnostics download with the raw web values by datapoint name and which
  function each storage module serves. The web password is redacted.

### Changed

- Every entity is named through a translation, so a German installation shows
  German names throughout (an English one keeps the names it had). Entity IDs
  do not change; only the displayed name does.
- Module devices are named through translations too (Pufferspeicher,
  Warmwasserspeicher, Heizkreismodul, PV-Einspeisung). Devices you renamed keep
  your name.
- The web "season outdoor temperature" is renamed *Außentemperatur
  Saisonumschaltung* / *Season changeover outdoor temperature* and is enabled by
  default. It is a slow average for the season changeover; the heating curve
  follows the averaged outdoor temperature instead.
- The web "fault heating setpoint" is renamed *Störsollwert Heizen
  (Notbetrieb)* / *Heating setpoint in fault mode*.
- The heating circuit's actual and target flow sensors are enabled by default
  and no longer diagnostic.
- The system pressure sensor starts disabled.

### Fixed

- **Hot water and heating circuit entities on the wrong module.** A storage
  module reports both blocks even when it uses one; the unused one reads 0 °C.
  Hot water entities (including the water heater) are now created only on the
  module whose tank reports a temperature, and heating circuit entities
  (including the climate entity and the circuit's number settings) only on the
  module whose circuit does. On an installation with heating on unit 50 and hot
  water on unit 51, this removes `water_heater.heating_storage_hot_water`,
  `climate.hot_water_storage_heating_circuit` and the v1 diagnostic duplicates;
  they show as *not provided* and can be deleted from the entity settings.
- The averaged outdoor temperature of a module without a heating circuit shows
  unknown instead of 0.0 °C.
- System pressure: 0 bar is shown as unknown instead of a fake 0.0 bar.
- Compressor block reason: values sent as a name (for example `LOW_FLOW`) are
  decoded, and a value that cannot be decoded is logged once with its raw
  form instead of silently showing unknown.

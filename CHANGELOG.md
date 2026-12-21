# Changelog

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

# Gap analysis: library fields, Home Assistant entities, web-only datapoints

Written 21 Dec 2026 for the "x-center integration v1" work. It compares three
things:

1. every field `kermi-xcenter-modbus` decodes,
2. the entities this integration created on the live installation (config entry
   `10.0.1.21_502`, 59 entities at the time of writing),
3. values only the controller's web interface serves.

**Polling does not change.** The library already reads every documented block
on every poll (`READINGS` and `SLOW` cover every component), so every Modbus
gap below is closed by adding entities only. No new register is read and no
read is added.

Legend: **✓** exists today · **new** added by part 1 (Modbus) · **web** added by
part 2 (web interface) · **–** deliberately not added · **later** candidate for a
later phase.

Entity keys are the unique-ID suffix (`<entry_id>_<key>`). New entities are
diagnostic and disabled by default unless noted.

## Modbus: heat pump (unit 40)

Every field is already an entity.

| Library field | Register | Entity key | Status |
| --- | --- | --- | --- |
| `energy_source.exit_temperature` | 1 | `heat_pump_energy_source_exit_temperature` | ✓ |
| `energy_source.inlet_temperature` | 2 | `heat_pump_energy_source_inlet_temperature` | ✓ |
| `energy_source.outdoor_temperature` | 3 | `heat_pump_energy_source_outdoor_temperature` | ✓ |
| `charging_circuit.flow_temperature` | 50 | `heat_pump_charging_circuit_flow_temperature` | ✓ |
| `charging_circuit.return_temperature` | 51 | `heat_pump_charging_circuit_return_temperature` | ✓ |
| `charging_circuit.flow_rate` | 52 | `heat_pump_charging_circuit_flow_rate` | ✓ |
| `power.cop` … `cop_cooling` | 100–103 | `heat_pump_power_cop*` | ✓ |
| `power.thermal_power*` | 104–107 | `heat_pump_power_thermal_power*` | ✓ (part 2 can source these from the web) |
| `power.electrical_power*` | 108–111 | `heat_pump_power_electrical_power*` | ✓ (part 2 can source these from the web) |
| `operating_hours.fan` / `storage_loading_pump` / `compressor` | 150–152 | `heat_pump_operating_hours_*` | ✓ |
| `status.state` | 200 | `heat_pump_status_state` | ✓ |
| `status.alarm` | 250 | `heat_pump_status_alarm` (binary) | ✓ |
| `pv_modulation.active` | 300 | `heat_pump_pv_modulation_active` (binary) | ✓ |
| `pv_modulation.power` | 301 | `heat_pump_pv_modulation_power` (+ disabled number) | ✓ |
| `pv_modulation.heating_setpoint` / `hot_water_setpoint` | 302/303 | numbers | ✓ |

## Modbus: storage system modules (units 50 and 51)

Both modules serve the same layout. Today the integration creates the same
sensor set for both, and part 1 keeps that: on Cor's installation the heating
module leaves the hot-water block at zero and the hot-water module leaves the
heating store at zero, which the sensors simply show.

| Library field | Register | Today | Part 1 |
| --- | --- | --- | --- |
| `storage.heating_temperature` | 1 | ✓ sensor | |
| `storage.heating_setpoint` | 2 | ✓ sensor | |
| `storage.cooling_temperature` | 50 | missing | **new** sensor `…_storage_cooling_temperature` |
| `storage.cooling_setpoint` | 51 | missing | **new** sensor `…_storage_cooling_setpoint` |
| `hot_water.temperature_actual` | 100 | water heater current temperature only | **new** sensor `…_hot_water_temperature_actual` |
| `hot_water.setpoint` (effective) | 101 | missing | **new** sensor `…_hot_water_setpoint` |
| `hot_water.constant_setpoint` | 102 | water heater target only | **new** sensor `…_hot_water_constant_setpoint` |
| `hot_water.boost_active` (one-shot charge) | 103 | water heater operation only | **new** binary sensor `…_hot_water_boost_active` |
| `hot_water.boost_setpoint` | 104 | water heater target only while charging | **new** sensor `…_hot_water_boost_setpoint` |
| `heating_circuit.status` | 150 | climate attribute `circuit_status` only | **new** enum sensor `…_heating_circuit_status` |
| `heating_circuit.temperature_actual` | 151 | climate current temperature only | **new** sensor `…_heating_circuit_temperature_actual` |
| `heating_circuit.setpoint` | 152 | climate target temperature only | **new** sensor `…_heating_circuit_setpoint` |
| `heating_circuit.operating_mode` | 153 | climate HVAC action only | **new** enum sensor `…_heating_circuit_operating_mode` |
| `heating_circuit.operating_type` | 154 | missing | **new** enum sensor `…_heating_circuit_operating_type` |
| `heating_circuit.energy_mode` | 155 | climate preset only | **new** enum sensor `…_heating_circuit_energy_mode` |
| `heating_circuit.curve_offset` | 156 | number (unit 50 only) | **new** read-only sensor on unit 51 only |
| `heating_circuit.season_selection` | 157 | climate HVAC mode only | **new** enum sensor `…_heating_circuit_season_selection` |
| `heating_circuit.summer/winter/cooling_on/cooling_off_threshold` | 158–161 | numbers (unit 50 only) | **new** read-only sensors on unit 51 only |
| `heating_circuit.summer_mode` / `cooling_mode` | 162/163 | binary sensors (unit 50 only) | **new** binary sensors on unit 51 |
| `external_heat_generator.heating_status` | 200 | missing | **new** enum sensor |
| `external_heat_generator.heating_mode` | 201 | missing | **new** enum sensor |
| `external_heat_generator.hot_water_status` | 202 | missing | **new** enum sensor |
| `external_heat_generator.hot_water_mode` | 203 | missing | **new** enum sensor |
| `sensors.t1` … `t4` | 250–253 | ✓ sensors (disabled) | |
| `sensors.outdoor_temperature` (raw) | 254 | missing | **new** sensor `…_sensors_outdoor_temperature` |
| `sensors.outdoor_temperature_averaged` | 255 | ✓ sensor (disabled) | (this is the value the heating curve uses) |
| `operating_hours.circuit_pump` | 300 | ✓ sensor | |
| `operating_hours.external_heat_generator` | 301 | ✓ sensor | |

Why the climate- and water-heater-backed values get their own sensors: those
entities record the values only as attributes, which the statistics engine does
not keep long-term and which the history graphs cannot plot next to a sensor.
The analysis phase needs flow setpoint, circuit temperature and circuit state as
first-class time series.

Why units 51's thresholds and offset are read-only sensors rather than numbers:
v1 adds no write path. The numbers for unit 50 already existed and stay as they
are.

Since 0.4.0 registers 154, 201 and 203 also have a select, where the module serves
the circuit or tank they are for.

## Modbus: heating circuit / universal module (unit 30)

Not fitted on Cor's installation (probe returns the truncated frame), so none
of these are created there. The integration already probes for the module and
creates nothing when it is absent.

| Library field | Register | Today | Part 1 |
| --- | --- | --- | --- |
| `heating_circuit.*` | 150–163 | climate, numbers, summer/cooling binaries | **new** the same circuit sensors as units 50/51 |
| `sensors.t1` … `t4` | 250–253 | missing | **new** sensors |
| `operating_hours.circuit_pump` | 300 | missing | **new** sensor |

## Modbus: photovoltaic feed-in (unit 2)

| Library field | Register | Today |
| --- | --- | --- |
| `surplus_power` | 1 | ✓ number (the PV automation writes it) |

## The unfitted-sensor sentinel

`0xD8F1` (-999.9 °C) is decoded to `None` by the library for every temperature
field, so every temperature entity, new or old, shows `unknown` for an unfitted
input. Covered by a test for an existing input (`sensors.t2` on unit 50) and a
new field (`storage.cooling_temperature`).

## Web interface only (part 2)

Datapoint config IDs are firmware constants taken from
[makerwolf/homeassistant-boesch](https://github.com/makerwolf/homeassistant-boesch)
`web_client.py` (verified there on IFM 1.6.5.x). "Probe" means Cor's read-only
probe of 21 Dec 2026 returned a value for it on his unit.

| Datapoint | Device | Probe | Part 2 |
| --- | --- | --- | --- |
| `HeatingCircuit_HeatingWaterMode` (curve / fixed / off) | 50 | ✓ (0 = curve) | **web** enum sensor |
| `HeatingCircuit_FixedSetpointHeating` | 50 | ✓ (0.0) | **web** sensor, diagnostic |
| `HeatingCircuit_FixedSetpointCooling` | 50 | not probed | **web** sensor, diagnostic |
| `HeatingCircuit_HeatingCurve` (9 points, -20…+20 °C) | 50 | ✓ readable | **web** 9 sensors |
| `HeatingCircuit_CoolingCurve` (5 points) | 50 | not probed | **web** 5 sensors, diagnostic |
| `HeatingCircuit_MixerPosition` | 50 | ✓ (61 %) | **web** sensor |
| `HeatingCircuit_MixerMode` / `ConfigMixingCircuit` / `RuntimeMixer` | 50 | locked at user level 10 | – (not readable) |
| `HP_Aussentemperatur_Saison` (season outdoor temperature) | 50 | not probed | **web** sensor, diagnostic |
| `EcoIDU_ErrorSetpointHeating` | 50 | not probed | **web** sensor, diagnostic |
| `EcoODU_CompressorBlockState` (enum 0–9) | 40 | not probed | **web** enum sensor |
| `EcoODU_Link_Druck_Flowmeter_Ladekreis` (system pressure) | 40 | not probed | **web** sensor |
| `EcoODU_CurrentOutputCapacity*` (thermal power, 0.01 kW) | 40 | ✓ total (4.65 kW) | **web** high-resolution option |
| `EcoODU_CurrentPowerInverter*` (electrical power, 0.01 kW) | 40 | ✓ total (0.97 kW) | **web** high-resolution option |
| `GlobalAlarmFlag` (0 none … 3 error) | controller | not probed | **web** enum sensor |
| `EcoODU_CurrentPowerInverter*PV` (PV share of electrical power) | 40 | – | later: config ID not known |
| `EcoODU_RequestedPower*` (requested power per mode) | 40 | – | later: config ID not known |
| `DH_SGReady1` / `DH_SGReady2` / `DH_SmartGridState` | controller | – | later: config ID not known |
| `EcoIDU_StateDigitalInput1…7` | 50 | – | later: config ID not known |
| `S0_1_W` | controller | – | later: config ID not known |
| `System_SoftwareUpdateState` and every update-page datapoint | controller | – | **never**: reading the update page with a pending status starts a firmware update in the web UI; the client refuses these IDs |
| `InitiateApplicationUpdate` | controller | – | **never** |

The "later" rows are web-only values from the brief whose datapoint config IDs
are not in any source available here. They can be added once their IDs are read
from the controller's `wellknown-datapoints.js` on Cor's firmware.

The high-resolution power option replaces the source of the eight existing power
sensors rather than adding new ones, so their entity IDs and long-term
statistics stay as they are. Modbus truncates these to 0.1 kW (about -3.5 %
electrical, which flatters COP by 2–3 %).

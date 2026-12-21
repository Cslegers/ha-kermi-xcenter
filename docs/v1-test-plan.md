# v1 test plan for Cor's installation

This is a short plan to run on the live Home Assistant once the v1 pull requests
are merged and HACS has updated the integration. It covers Part 1 (Modbus
entities) and Part 2 (the read-only web interface). Nothing in it writes to the
heat pump.

## Before you start

- Note the current state of three existing entities. You will compare against
  them: the heat pump's electrical and thermal power, the heating circuit's
  `climate` current temperature, and the hot water heater's current temperature.
- Your HA runs in German. Since HA 2026.9, new entities get entity IDs in the
  configured language, so the IDs below are **predicted** from the German names
  with your area (Technikraum) and device names (Wärmepumpe, Pufferspeicher,
  Warmwasserspeicher). Existing IDs do not change. If an ID differs, look the
  entity up by name under *Einstellungen → Geräte & Dienste → Entitäten*, or by
  unique ID: `01M206ASP05N4K9MEEEM4KB7EB_<key>` with the key from the tables.

## 1. Update and regression check

1. Update the integration in HACS and restart HA.
2. The config entry loads without errors in the log (`custom_components.kermi_xcenter`).
3. All 59 existing entities keep their entity IDs and values. Spot-check
   `binary_sensor.technikraum_warmepumpe_photovoltaic_feed_in_mismatch` and the
   heat pump power sensors.
   Pufferspeicher, Warmwasserspeicher and PV-Einspeisung Wärmepumpe are still
   listed as connected via Wärmepumpe, with their names and area unchanged (the
   link now uses the device id instead of the deprecated `via_device`).
4. 45 new Modbus entities exist, **all disabled** and in the diagnostic
   category. No web entities appear while the web option is off.

## 2. Part 1: Modbus entities

Enable the entities below (device page → *Diagnose* → *N deaktivierte
Entitäten*), wait one poll, then check:

- `…_heizkreis_isttemperatur` on Pufferspeicher matches the heating circuit
  `climate` current temperature (about 30 °C on 21 Dec).
- `…_heizkreis_status` on Pufferspeicher reads heating ("Heizen") while the
  heat pump heats; on Warmwasserspeicher it reads off.
- `…_warmwasser_isttemperatur` on Warmwasserspeicher matches the water heater's
  current temperature (about 48 °C); `…_warmwasser_sollwert` matches its target.
- `…_aussentemperatur_modul` is close to the heat pump outdoor temperature, or
  `unknown` if no sensor is wired to the module.
- **Unfitted inputs:** `…_kuhlspeicher` (cooling store) should read `unknown`,
  not -999.9. Any temperature showing -999.9 is a bug: report it.
- Enum sensors show a translated state, never a number. A raw number or an
  error in the log means the unit sent a value the documentation does not list:
  note the value.
- After a day, check that the Modbus poll interval is unchanged (no extra
  timeouts in the log).

| Entity ID (predicted) | Name | Unique-ID key |
| --- | --- | --- |
| `sensor.technikraum_pufferspeicher_kuhlspeicher` | Kühlspeicher | `storage_heating_storage_cooling_temperature` |
| `sensor.technikraum_pufferspeicher_kuhlspeicher_sollwert` | Kühlspeicher Sollwert | `storage_heating_storage_cooling_setpoint` |
| `sensor.technikraum_pufferspeicher_warmwasser_isttemperatur` | Warmwasser Isttemperatur | `storage_heating_hot_water_temperature_actual` |
| `sensor.technikraum_pufferspeicher_warmwasser_sollwert` | Warmwasser Sollwert | `storage_heating_hot_water_setpoint` |
| `sensor.technikraum_pufferspeicher_warmwasser_konstanter_sollwert` | Warmwasser konstanter Sollwert | `storage_heating_hot_water_constant_setpoint` |
| `sensor.technikraum_pufferspeicher_sollwert_einmalladung` | Sollwert Einmalladung | `storage_heating_hot_water_boost_setpoint` |
| `sensor.technikraum_pufferspeicher_heizkreis_status` | Heizkreis Status | `storage_heating_heating_circuit_status` |
| `sensor.technikraum_pufferspeicher_heizkreis_isttemperatur` | Heizkreis Isttemperatur | `storage_heating_heating_circuit_temperature_actual` |
| `sensor.technikraum_pufferspeicher_heizkreis_sollwert` | Heizkreis Sollwert | `storage_heating_heating_circuit_setpoint` |
| `sensor.technikraum_pufferspeicher_heizkreis_betriebsmodus` | Heizkreis Betriebsmodus | `storage_heating_heating_circuit_operating_mode` |
| `sensor.technikraum_pufferspeicher_heizkreis_betriebsart` | Heizkreis Betriebsart | `storage_heating_heating_circuit_operating_type` |
| `sensor.technikraum_pufferspeicher_heizkreis_energiemodus` | Heizkreis Energiemodus | `storage_heating_heating_circuit_energy_mode` |
| `sensor.technikraum_pufferspeicher_manuelle_saisonauswahl` | Manuelle Saisonauswahl | `storage_heating_heating_circuit_season_selection` |
| `sensor.technikraum_pufferspeicher_externer_warmeerzeuger_status_heizen` | Externer Wärmeerzeuger Status Heizen | `storage_heating_external_heat_generator_heating_status` |
| `sensor.technikraum_pufferspeicher_externer_warmeerzeuger_betriebsart_heizen` | Externer Wärmeerzeuger Betriebsart Heizen | `storage_heating_external_heat_generator_heating_mode` |
| `sensor.technikraum_pufferspeicher_externer_warmeerzeuger_status_warmwasser` | Externer Wärmeerzeuger Status Warmwasser | `storage_heating_external_heat_generator_hot_water_status` |
| `sensor.technikraum_pufferspeicher_externer_warmeerzeuger_betriebsart_warmwasser` | Externer Wärmeerzeuger Betriebsart Warmwasser | `storage_heating_external_heat_generator_hot_water_mode` |
| `sensor.technikraum_pufferspeicher_aussentemperatur_modul` | Außentemperatur (Modul) | `storage_heating_sensors_outdoor_temperature` |
| `sensor.technikraum_warmwasserspeicher_kuhlspeicher` | Kühlspeicher | `storage_hot_water_storage_cooling_temperature` |
| `sensor.technikraum_warmwasserspeicher_kuhlspeicher_sollwert` | Kühlspeicher Sollwert | `storage_hot_water_storage_cooling_setpoint` |
| `sensor.technikraum_warmwasserspeicher_warmwasser_isttemperatur` | Warmwasser Isttemperatur | `storage_hot_water_hot_water_temperature_actual` |
| `sensor.technikraum_warmwasserspeicher_warmwasser_sollwert` | Warmwasser Sollwert | `storage_hot_water_hot_water_setpoint` |
| `sensor.technikraum_warmwasserspeicher_warmwasser_konstanter_sollwert` | Warmwasser konstanter Sollwert | `storage_hot_water_hot_water_constant_setpoint` |
| `sensor.technikraum_warmwasserspeicher_sollwert_einmalladung` | Sollwert Einmalladung | `storage_hot_water_hot_water_boost_setpoint` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_status` | Heizkreis Status | `storage_hot_water_heating_circuit_status` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_isttemperatur` | Heizkreis Isttemperatur | `storage_hot_water_heating_circuit_temperature_actual` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_sollwert` | Heizkreis Sollwert | `storage_hot_water_heating_circuit_setpoint` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_betriebsmodus` | Heizkreis Betriebsmodus | `storage_hot_water_heating_circuit_operating_mode` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_betriebsart` | Heizkreis Betriebsart | `storage_hot_water_heating_circuit_operating_type` |
| `sensor.technikraum_warmwasserspeicher_heizkreis_energiemodus` | Heizkreis Energiemodus | `storage_hot_water_heating_circuit_energy_mode` |
| `sensor.technikraum_warmwasserspeicher_manuelle_saisonauswahl` | Manuelle Saisonauswahl | `storage_hot_water_heating_circuit_season_selection` |
| `sensor.technikraum_warmwasserspeicher_externer_warmeerzeuger_status_heizen` | Externer Wärmeerzeuger Status Heizen | `storage_hot_water_external_heat_generator_heating_status` |
| `sensor.technikraum_warmwasserspeicher_externer_warmeerzeuger_betriebsart_heizen` | Externer Wärmeerzeuger Betriebsart Heizen | `storage_hot_water_external_heat_generator_heating_mode` |
| `sensor.technikraum_warmwasserspeicher_externer_warmeerzeuger_status_warmwasser` | Externer Wärmeerzeuger Status Warmwasser | `storage_hot_water_external_heat_generator_hot_water_status` |
| `sensor.technikraum_warmwasserspeicher_externer_warmeerzeuger_betriebsart_warmwasser` | Externer Wärmeerzeuger Betriebsart Warmwasser | `storage_hot_water_external_heat_generator_hot_water_mode` |
| `sensor.technikraum_warmwasserspeicher_aussentemperatur_modul` | Außentemperatur (Modul) | `storage_hot_water_sensors_outdoor_temperature` |
| `sensor.technikraum_warmwasserspeicher_parallelverschiebung_heizkurve` | Parallelverschiebung Heizkurve | `storage_hot_water_heating_circuit_curve_offset` |
| `sensor.technikraum_warmwasserspeicher_sommerbetrieb_heizen_aus` | Sommerbetrieb (Heizen aus) | `storage_hot_water_heating_circuit_summer_threshold` |
| `sensor.technikraum_warmwasserspeicher_winterbetrieb_heizen_ein` | Winterbetrieb (Heizen ein) | `storage_hot_water_heating_circuit_winter_threshold` |
| `sensor.technikraum_warmwasserspeicher_kuhlbetrieb_ein` | Kühlbetrieb ein | `storage_hot_water_heating_circuit_cooling_on_threshold` |
| `sensor.technikraum_warmwasserspeicher_kuhlbetrieb_aus` | Kühlbetrieb aus | `storage_hot_water_heating_circuit_cooling_off_threshold` |
| `binary_sensor.technikraum_pufferspeicher_einmalladung_warmwasser` | Einmalladung Warmwasser | `storage_heating_hot_water_boost_active` |
| `binary_sensor.technikraum_warmwasserspeicher_einmalladung_warmwasser` | Einmalladung Warmwasser | `storage_hot_water_hot_water_boost_active` |
| `binary_sensor.technikraum_warmwasserspeicher_sommerbetrieb` | Sommerbetrieb | `storage_hot_water_heating_circuit_summer_mode` |
| `binary_sensor.technikraum_warmwasserspeicher_kuhlbetrieb` | Kühlbetrieb | `storage_hot_water_heating_circuit_cooling_mode` |

## 3. Part 2: web interface

1. *Integration → Konfigurieren*: switch on the web interface, enter the
   x-center web password, leave high-resolution power off, save.
   - A wrong password must be rejected in the form ("Ungültige Anmeldedaten").
   - Open the dialog again: the password field is empty. Saving with it empty
     keeps the stored password.
2. After the reload, these entities appear, **enabled**:

| Entity ID (predicted) | Name | Unique-ID key |
| --- | --- | --- |
| `sensor.technikraum_pufferspeicher_heizmodus` | Heizmodus | `web_heating_mode` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_1_20_degc` | Heizkurve Stützpunkt 1 (-20 °C) | `web_heating_curve_minus_20` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_2_15_degc` | Heizkurve Stützpunkt 2 (-15 °C) | `web_heating_curve_minus_15` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_3_10_degc` | Heizkurve Stützpunkt 3 (-10 °C) | `web_heating_curve_minus_10` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_4_5_degc` | Heizkurve Stützpunkt 4 (-5 °C) | `web_heating_curve_minus_5` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_5_0_degc` | Heizkurve Stützpunkt 5 (0 °C) | `web_heating_curve_0` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_6_5_degc` | Heizkurve Stützpunkt 6 (5 °C) | `web_heating_curve_5` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_7_10_degc` | Heizkurve Stützpunkt 7 (10 °C) | `web_heating_curve_10` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_8_15_degc` | Heizkurve Stützpunkt 8 (15 °C) | `web_heating_curve_15` |
| `sensor.technikraum_pufferspeicher_heizkurve_stutzpunkt_9_20_degc` | Heizkurve Stützpunkt 9 (20 °C) | `web_heating_curve_20` |
| `sensor.technikraum_pufferspeicher_mischer_offnung` | Mischer-Öffnung | `web_mixer_position` |
| `sensor.technikraum_warmepumpe_verdichter_blockierung` | Verdichter-Blockierung | `web_compressor_block_state` |
| `sensor.technikraum_warmepumpe_anlagendruck` | Anlagendruck | `web_charging_circuit_pressure` |
| `sensor.technikraum_warmepumpe_alarmzustand` | Alarmzustand | `web_alarm_level` |

   Expected on today's settings: heating mode "Heizkurve", fixed setpoint
   irrelevant, mixer about 61 %, curve points matching the curve on the
   x-center web page, alarm level "Kein Alarm" with no active alarm.
3. These appear **disabled** (diagnostic); enable them to check:

| Entity ID (predicted) | Name | Unique-ID key |
| --- | --- | --- |
| `sensor.technikraum_pufferspeicher_konstanter_sollwert_heizen` | Konstanter Sollwert Heizen | `web_fixed_setpoint_heating` |
| `sensor.technikraum_pufferspeicher_konstanter_sollwert_kuhlen` | Konstanter Sollwert Kühlen | `web_fixed_setpoint_cooling` |
| `sensor.technikraum_pufferspeicher_saison_aussentemperatur` | Saison-Außentemperatur | `web_season_outdoor_temperature` |
| `sensor.technikraum_pufferspeicher_storsollwert_heizen` | Störsollwert Heizen | `web_error_setpoint_heating` |
| `sensor.technikraum_pufferspeicher_kuhlkurve_stutzpunkt_1_15_degc` | Kühlkurve Stützpunkt 1 (15 °C) | `web_cooling_curve_15` |
| `sensor.technikraum_pufferspeicher_kuhlkurve_stutzpunkt_2_25_degc` | Kühlkurve Stützpunkt 2 (25 °C) | `web_cooling_curve_25` |
| `sensor.technikraum_pufferspeicher_kuhlkurve_stutzpunkt_3_30_degc` | Kühlkurve Stützpunkt 3 (30 °C) | `web_cooling_curve_30` |
| `sensor.technikraum_pufferspeicher_kuhlkurve_stutzpunkt_4_35_degc` | Kühlkurve Stützpunkt 4 (35 °C) | `web_cooling_curve_35` |
| `sensor.technikraum_pufferspeicher_kuhlkurve_stutzpunkt_5_40_degc` | Kühlkurve Stützpunkt 5 (40 °C) | `web_cooling_curve_40` |

4. Switch on **high-resolution power**. The heat pump's power sensors now show
   two decimals (for example 0.97 kW instead of 0.9 kW). Their entity IDs and
   history stay the same.
5. **Failure handling, Modbus must keep working in each case:**
   - **Wrong password:** change the web password on the x-center's own web
     page (the integration keeps the old one). Once the web session expires
     and the integration has to log in again, a
     repair issue "x-center-Webinterface hat das Passwort abgelehnt" appears,
     the web entities become unavailable, the power sensors fall back to one
     decimal, and every Modbus entity keeps updating. Search the log for the
     password: it must not appear.
   - Enter the new password via *Konfigurieren* (saving reloads the
     integration). The repair issue disappears. After a rejected password the
     integration stops logging in until it is reloaded, so changing the
     password back on the x-center alone is not enough: reload as well.
6. Switch the web interface off. All web entities become unavailable (remove
   them if you like), power sensors return to Modbus values, and the stored
   password is gone from the config entry.

## What could not be verified without the real unit

- **Cooling store, boost, external heat generator, unit 30:** your system has
  no cooling store, no external generator and no universal module (unit 30
  answers with malformed responses). The registers are implemented from Kermi's
  documentation; the cooling store should read `unknown`.
- **Register 152 (heating circuit setpoint) and the hot water boost flag** were
  not observed changing; their meaning is from the documentation only.
- **Enum values** the documentation does not list would make the Modbus decode
  fail (existing behaviour of the library). Not seen so far.
- **Web datapoints never probed on your unit:** per-mode power, the cooling
  setpoint and curve, season outdoor temperature, error setpoint, compressor
  block state, charging circuit pressure and the global alarm. The IDs come from
  the makerwolf Bösch integration (same controller, `Rubin_` and `EcoODU_` IDs);
  a different firmware could return nothing for them. The entities then stay
  `unknown`.
- **Which web device serves the circuit datapoints:** assumed to be the device
  with address 50 (heating storage), as on your probe. Not confirmed for 51.
- **Size of the Modbus truncation error** (about -3.5 % on power) was not
  re-measured against the web values.
- **Firmware version** of your x-center was not recorded; the web API may differ
  on other versions.
- **German entity IDs** above are predicted, not observed.
- **Core-repo config-flow tests** do not run in the local harness (a socket
  restriction in the harness on `main` too); they run in the HACS suite.

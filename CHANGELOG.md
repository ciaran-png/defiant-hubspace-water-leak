# Changelog

## Unreleased

ESPHome config for the takeover. None of this has been run on the detector yet. It passes `esphome config` and `esphome compile` under ESPHome 2026.10.0. The chip logic is tested against a simulated bus, and the two delays of "Water" were run in ESPHome's own code on a computer with made-up voltages.

- New **Sensor fault** entity: on when either sensor chip has not answered for 5 seconds. Temperature and Humidity then go to unknown and Tamper to off.
- A chip counts as online only after its id and set-up writes check out.
- **Water** turns on after 5 seconds of wet, so a single half-second spike on a dry rope no longer does it. Dry gaps under 2 seconds are bridged, so a leak whose reading dips for a moment is neither cleared nor held back. The cost: spikes in quick succession, or one wet burst of about 2.6 seconds, can still turn it on.
- **Tamper** works again after the accelerometer loses power for less than a second. Before, nothing noticed that its motion detection was off.
- Motion in the second before a missed poll, or while the ESP32 restarts, now shows on Tamper instead of being cleared.
- Sensor fault also turns on when the accelerometer accepts its set-up but its status cannot be read. The fault clears about a second after the chip is back.
- **Humidity** shows 100 % at full scale. Before, a raw reading of `0x8000` would have shown 0 %.
- Docs: two limits that are not proven either way. Only accelerometer chip id `0x23` is accepted, and a 3.3 V rail that sags while both chips still answer could hide a leak with no fault shown.

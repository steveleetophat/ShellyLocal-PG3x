# BLU / BTHome Design

ShellyLocal does not require Bluetooth hardware in the eisy.

The data path is:

BLU sensor -> Bluetooth advertisement -> compatible Shelly gateway -> local Shelly BTHome API/WebSocket -> ShellyLocal -> IoX node

The plugin reads dynamic BTHome components with `Shelly.GetComponents(dynamic_only=true)` and uses `BTHome.GetObjectInfos` to determine the sensor type and unit.

Common BTHome sensor values are mapped to IoX units such as Celsius, relative humidity, lux, hPa, degrees, percent and On/Off.

A BLU device itself is represented separately so battery percentage and RSSI are visible even when it has multiple sensor objects.

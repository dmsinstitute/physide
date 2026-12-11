# Harness — wren4_budget_camera_quadcopter

PASS · 13 cut(s) · 2 loom(s) · 5 connector(s)

## Findings

- **PASS** `pin_map_declared` fc_aio: 5 pin(s) declared
- **PASS** `pin_map_declared` camera: 2 pin(s) declared
- **PASS** `pin_map_declared` xt30_host: 2 pin(s) declared
- **PASS** `pin_map_declared` xt30_pack: 2 pin(s) declared
- **PASS** `pin_map_declared` radio_receiver: 4 pin(s) declared

## Cut list

| Label | Net | From | To | Cut (mm) | AWG | Loom |
| --- | --- | --- | --- | ---: | ---: | --- |
| W001 | main_battery | battery.power | fc_aio.battery | 120 | 16 | loom_power |
| W002 | bus_capacitor | battery.power | bus_capacitor.power | 117 | 18 | loom_power |
| W003 | motor_phases_1 | fc_aio.esc_1 | motor_1.phases | 159 | 20 | loom_power |
| W004 | motor_phases_2 | fc_aio.esc_2 | motor_2.phases | 129 | 20 | loom_power |
| W005 | motor_phases_3 | fc_aio.esc_3 | motor_3.phases | 159 | 20 | loom_power |
| W006 | motor_phases_4 | fc_aio.esc_4 | motor_4.phases | 129 | 20 | loom_power |
| W007 | avionics_5v | fc_aio.bec_5v | buzzer.power | 77 | 24 | loom_power |
| W008 | avionics_5v | buzzer.power | radio_receiver.power | 74 | 24 | loom_power |
| W009 | avionics_5v | fc_aio.bec_5v | fc_aio.cam_5v | 91 | 24 | loom_power |
| W010 | avionics_5v | fc_aio.cam_5v | camera.power | 150 | 24 | loom_power |
| W011 | rc_crsf | radio_receiver.crsf | fc_aio.crsf | 85 | - | loom_signal |
| W012 | rc_antenna_rf | radio_receiver.antenna | rc_antenna.feed | 83 | - | loom_signal |
| W013 | buzzer_ctrl | fc_aio.buzzer_out | buzzer.ctrl | 78 | - | loom_signal |

## Pin maps

### xt30_host (declared)
- pin 1: VBAT+
- pin 2: GND

### xt30_pack (declared)
- pin 1: VBAT+
- pin 2: GND

### fc_aio (declared)
- pin BAT+: VBAT
- pin GND: GND
- pin R1/T1: CRSF
- pin 5V: 5V_OUT
- pin BZ-: BUZZER

### camera (declared)
- pin RED: 5V
- pin BLACK: GND

### radio_receiver (declared)
- pin 1: 5V
- pin 2: GND
- pin 3: RX_CRSF
- pin 4: TX_CRSF

EMC/SI and UL legal ampacity are not included. artifact_sha256=d12a2a034b24d0e57963f462206ac543c385ed348f9d36872f58fe352f662100

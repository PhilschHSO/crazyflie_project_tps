# LED meanings: Crazyflie 2.1 Brushless

Source: Bitcraze tutorial
[Getting started with the Crazyflie 2.1 Brushless](https://www.bitcraze.io/documentation/tutorials/getting-started-with-crazyflie-brushless/),
section "Understanding the LEDs". The firmware docs have no separate LED page.

## LED positions

Each arm has one LED:

| LED | Position | Color |
|-----|----------|-------|
| M1 | front right | red |
| M4 | front left | red/green |
| M2 | back right | blue |
| M3 | back left | blue |

The blue LEDs mark the **back** of the drone. Use them to orient it before flying.

## States

| What you see | Meaning |
|--------------|---------|
| M2 + M3 solid blue, M1 blinks red **twice per second** | Ready to fly, all good |
| M2 + M3 solid blue, M1 blinks red **every 2 seconds** | Sensors not calibrated: put it on a level surface and keep it still |
| M4 flickers red and/or green | Radio link active: green = receiving data, red = sending data |
| M1 solid red | Battery low: land and recharge |
| M3 blinks blue, M2 solid blue | Charging over USB (drone powered on); fully charged when both are solid |
| M2 + M3 blink blue about once per second | Bootloader mode (firmware update) |
| M1 repeats **5 short red pulses**, then a longer pause | Self-test failed (hardware problem) |

## Startup sequence

After power-on the drone goes through these phases, each with its own LED pattern:

1. Self-test
2. Sensor calibration (keep it flat and still)
3. Ready to fly

That is why the pattern changes during the first seconds. Charging and radio
traffic use other LEDs on top of this.

## Not documented

- Arming: the tutorial does not say whether the armed/disarmed state is shown on the LEDs.

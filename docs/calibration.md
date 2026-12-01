# Sensor calibration: Crazyflie 2.1 Brushless

The onboard sensors (gyroscope/accelerometer) calibrate **automatically at every
power-on**. There is no manual calibration button. At startup the drone measures
the sensor offsets while standing still and compensates for them from then on.

## How to get a good calibration

1. Place the drone on a **flat, solid surface** (table or floor, not in your hand).
2. Power it on or plug in the battery.
3. **Don't move it for a few seconds**. Don't bump the table or pull the USB cable.
4. Check the LEDs (see [leds.md](leds.md)):

| M1 (front right, red) | Meaning |
|-----------------------|---------|
| blinks **twice per second** | Calibrated, ready to fly |
| blinks **every 2 seconds** | Not calibrated yet, or calibration was disturbed |

## If calibration doesn't finish

Restarting is the only way to calibrate again:

1. Power the drone off.
2. Put it down flat.
3. Power it on again and leave it still.

Plugging in the battery while the drone is on USB can also cause a restart. Make
sure it is lying flat when you do that.

## Drift in flight

If the drone drifts to one side even though it calibrated correctly, check:

- bent or damaged propellers
- battery not centered or loose in the holder
- propellers mounted in the wrong rotation direction

A slight drift can probably be compensated with roll/pitch trim in cfclient.
*Not verified for the current cfclient version (2026.8.1).*

## Not covered here

Calibrating positioning systems (Lighthouse, Loco Positioning, Flow Deck) is
a separate procedure. It is only needed when such a deck is in use.

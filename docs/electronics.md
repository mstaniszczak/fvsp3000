# Electronics and motion control

Part of the [FVSP 3000 design notes](design.md). Tags: **[DECIDED]** · **[PROPOSAL]** · **[OPEN]** · **[DONE]**.

## Main parts

| Part | Notes |
|---|---|
| Raspberry Pi 4B | **[DECIDED]** with heatsink and fan; plans the motion, serves the web page, drives the display |
| Raspberry Pi Pico (RP2040) | **[DECIDED]** own firmware; plays back motion segments, watches endstops and the emergency stop |
| TMC2209 driver modules (Adafruit) | at most about 29 V, so a 24 V supply only |
| 24 V power supply | Mean Well LRS-150-24; an LRS-100-24 would also do |

The full list with sources is in the [BOM](bom.md).

## Drive settings

- **[PROPOSAL]** NEMA17 motor current: 0.8–1.0 A RMS to start with.
- **[DECIDED]** Physical endstops instead of sensorless homing: one on X, one on each side of Y.
- **[DECIDED]** Slotted optical endstops Vishay TCST2103 (3.1 mm slot, 1 mm aperture, lugs for M3), four of them: X, Y-left, Y-right, pen lift. A flag on the carriage enters the slot.
- **[PROPOSAL]** Wiring: a 3-wire lead to every endstop (LED anode, output, common ground for cathode and emitter); resistors at the Pico: 150 Ω from 3.3 V to the anode (about 14 mA), 10 kΩ pulling the output up to 3.3 V. Beam free = low, flag in the slot or a broken wire = high (a fault stops the machine instead of letting it run on). Mounts and flags are not designed yet.

## Motion control

**[DECIDED]** Own firmware on a Raspberry Pi Pico, with Adafruit TMC2209 boards as motor drivers. Klipper and ready-made controller boards were considered and dropped.

Considered earlier:

1. **A ready-made board running Klipper** (BTT SKR Mini E3 V3.0 with 4 drivers, or BTT SKR V1.4 with five TMC2209s).
2. **Raspberry Pi + Raspberry Pi Pico.** Chosen. Variants considered:
   - Klipper on the Pico with TMC2209 modules on a custom board (rejected),
   - **own firmware (chosen):** the Pi plans the trajectory in Python; the Pico only plays back motion segments from a queue, watches the endstops, homes the axes and reacts to the emergency stop and to loss of communication.

Decisions:

- **[DECIDED]** No step generation straight from Python on the Raspberry Pi GPIO.
- **[DECIDED]** Firmware in C (Pico SDK), as simple as possible; all the logic in Python (see [software](software.md)).
- Effort estimate for own firmware: a first square after 2–3 weekends, reliable long drawings after 1–2 months of evenings.

## Pico pin budget [PROPOSAL]

The Pico has 26 GPIOs broken out. It connects to the Raspberry Pi over USB, which takes no pins.

**[DECIDED]** A plain Pico (RP2040). The pen is lifted by a NEMA8 8HS12-0494H stepper on the fourth stepper channel, with homing; an MG90S servo is the fallback (the PWM output stays in the firmware).

**[DECIDED] Raspberry Pi 4B, network and operation.** Power for the Pi: a 24 V to 5 V converter rated at 3 A or more. To be measured: the height of the board with heatsink and fan (the bay offers 28 mm of depth at that spot, the bay itself is 55 mm wide).

- The display stays: a 2.42" OLED without touch. A touchscreen was dropped (configuration and operation are covered by the web page).
- The plotter serves a web page from the Raspberry Pi; there is no phone app. The page shows state, progress, current pen, pause, stop.
- Jobs are sent over the network by the exporter on the PC (HTTP to the plotter address, e.g. `fvsp.local`); saving to a file remains available.
- First Wi-Fi setup: when the plotter finds no known network, it opens its own access point; after connecting with a phone, the network is chosen and the password entered on the page (NetworkManager, `nmcli`). The OLED then shows the address.
- **[PROPOSAL]** The system (Raspberry Pi OS Lite, no desktop) runs read-only, because the power switch cuts 24 V and the Pi goes down without a shutdown.

| Function | Pins |
|---|---|
| STEP + DIR for X, Y-left, Y-right, pen lift | 8 |
| Driver EN (shared) | 1 |
| UART to the TMC2209s (one line, drivers told apart by the MS1/MS2 address) | 1–2 |
| Endstops: X, Y-left, Y-right, pen lift | 4 |
| Emergency stop (second contact of the mushroom button; open = stop) | 1 |
| Table HV supply enable | 1 |
| **Total** | **16–17** |
| Free | 9–10 |
| With the rotating-cap magazine (variant A): STEP + DIR of the fifth motor, second UART line, jaw servo PWM | +4–5, 20–22 in total, 4–6 free |

The two Y motors have separate STEP lines so the gantry can be homed on two endstops. Four UART addresses (MS1/MS2) are just enough for four drivers; a fifth needs a second UART line.

## Emergency stop [DECIDED]

A hardware path, independent of the Pico and the Raspberry Pi:

- a latching mushroom button (two NC contacts), a separate "arm" button (momentary, NO) and a 24 V power relay with two contact pairs (flyback diode on the coil);
- **self-holding circuit:** the relay coil is fed through the NC contact of the mushroom button in series with the "arm" button, which is bridged by the first contact pair of the relay. The relay pulls in only after "arm" is pressed and then holds itself; pressing the mushroom button or losing 24 V drops it. **Releasing the mushroom button or the return of power switches nothing on** – "arm" has to be pressed deliberately;
- the second contact pair feeds 24 V to the motor supply of the TMC2209 drivers and to the converter of the HV supply;
- the second contact of the mushroom button goes to a Pico input (open or broken wire = stop), so that the firmware clears the queue and the service shows an error and requires homing;
- after start-up, after an error and after a stop, the Pico firmware keeps the drivers disabled (EN) and the HV enable output off until an explicit command from the Raspberry Pi; arming the relay therefore causes neither motion nor high voltage with a healthy Pico, and with a hung one the watchdog (below) and the need to press "arm" protect against it;
- watchdog in the Pico: while moving or homing, the Pico stops by itself after 0.5 s without a frame from the Raspberry Pi (USB unplugged, service hung);
- the Raspberry Pi, the Pico and the driver logic stay powered, so the state remains visible on the web page and the display;
- once power is cut, the motors let go, the pen drops onto the paper and the position is unknown: recovery is "arm", clearing the error and homing;
- **to be verified on the hardware before the first move:** releasing the mushroom button without "arm" does not restore 24 V; loss and return of power does not restore 24 V; after arming, without a command from the Pi there is neither motion nor HV; the mushroom button stops motion with USB unplugged;
- **[OPEN]** where the mushroom button and the "arm" button go in the enclosure (proposal: right side of the front console), the relay type; to be checked during commissioning whether the drivers tolerate their motor supply being cut while moving.

## Accelerometer on the head [PROPOSAL]

An idea borrowed from nozzle-mounted accelerometers on 3D printers. Assessment: not as a permanent part of the control loop, only as a measuring tool during commissioning.

- The HP 7225A used accelerometers to damp vibration in a feedback loop, because its linear stepper motors had almost no damping of their own. Here there are belts, rails and microstepping drivers, and the drawing speed is limited by ink flow from the technical pen (20 mm/s assumed), so ringing after corners should be small.
- On a 3D printer the accelerometer is used for a one-off resonance measurement for input shaping. With own firmware such compensation would have to be written into the planner on the Raspberry Pi.
- Sensible use: an SPI accelerometer (e.g. ADXL345) wired straight to the Raspberry Pi for the duration of the measurements, with a Python script recording vibration during test moves; from that, the choice of accelerations, belt tension and driver settings. The Pico takes no part.
- To be provided in the head: two holes for the accelerometer board and room for the wire. Vibration compensation in the planner only if the measurements show it is needed.

## Status display

**[DECIDED]** An OLED display, 3.3 V, connected to the Raspberry Pi. Size: 2.42" (128 × 64, SSD1309), on the left of the enclosure front; a 0.91" one turned out to be too small. Chosen module: MSALAMON 2.42" (board 70.9 × 43.4 mm, 3.3–5 V supply, 3.3 V logic, I2C or SPI selected by jumpers on the back, SPI by default). The board pocket in the enclosure model has that size; the position of the window relative to the board is to be measured on the actual part. **[PROPOSAL]** Keep SPI and connect it to the SPI of the Raspberry Pi.

**[PROPOSAL]** Screen layout (128 × 64): state and remaining time at the top, a large progress bar with a percentage in the middle, pen number and width plus speed at the bottom. Exceptional states (homing, pen change, pause, error) take the whole screen in large type.

The display is driven from Python on the Raspberry Pi; the Pico stays limited to motors, endstops and the emergency stop (firmware as simple as possible, logic in Python). The Pi knows the progress and the pen number itself, and takes speed and state (homing, error, stop) from the Pico status frames. Drawback: if the Pi hangs, the screen freezes.

Alternatives that were considered:

- VFD: the best looking, but expensive.
- OLED (SSD1306 0.96" or SSD1309 2.42", also HD44780-compatible character modules): glows much like a VFD, runs on 3.3 V over I2C; ready-made Python libraries (e.g. `luma.oled`).
- 2004 character LCD with an I2C backpack (PCF8574): the cheapest, but usually powered from 5 V; the I2C lines then need pull-ups to 3.3 V or a level shifter, because the Raspberry Pi pins are not 5 V tolerant.

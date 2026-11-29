# FVSP 3000 — Raspberry Pi ↔ Pico protocol, version 1

Code: `fvsp_protokol.py` (frames, states, errors), `fvsp_stale.py` (motion segment). On the Pi side the `Pico` class
in `pi/fvsp_pico.py`; the simulator in `tests/symulator_pico.py`. The C firmware has to use the same numbers.

Command names are the Polish names used in the code; their meaning is given next to them.

## Frame

Before encoding: `type (1) | seq (1) | data (0–240) | CRC16 (2)`. CRC16-CCITT (polynomial 0x1021, initial value 0xFFFF)
over the type, seq and data fields. On the wire the frame is COBS-encoded and terminated with a `0x00` byte, so a zero occurs
only as the end of a frame. After corruption the receiver loses one frame at most.

The Pi sends a command with the next sequence number (0–254). The Pico **always** answers with a STAN frame carrying the same number.
A STAN frame with number 255 is sent by the Pico on its own: emergency stop, endstop hit during motion, end of homing.

## Commands Pi → Pico

| Type | Name | Data | Action |
|---|---|---|---|
| 0x01 | PORCJE (segments) | n × (increment x, y, z as int32), up to 20 per frame | appends segments to the queue; motion starts at once |
| 0x02 | STAN (state) | — | query only |
| 0x03 | STOP | — | stops immediately and clears the queue |
| 0x04 | WLACZ (enable) | 1 or 0 | powers or releases the motors |
| 0x05 | BAZUJ (home) | axis (0 x, 1 y, 2 z), fast increment, slow increment | approach the endstop, back off, slow approach; that is the axis zero |
| 0x06 | POZYCJA (position) | x, y, z (int32, steps) | sets the position counters |
| 0x07 | WYJSCIE (output) | number, value | 0 = table HV supply |
| 0x08 | KASUJ (clear) | — | clears the error and the underrun flag (impossible while the emergency stop is pressed) |

## STAN reply (0x80), 21 bytes

`state (1) | flags (1) | error (1) | free (2) | executed (4) | x (4) | y (4) | z (4)`

- **state:** 0 idle, 1 moving, 2 homing, 3 stopped (after an emergency stop or an endstop; requires KASUJ).
- **flags (bits 0–7):** endstop X, Y left, Y right, Z, emergency stop, motors powered, HV on, queue underrun.
- **error:** 0 none, 1 queue full, 2 emergency stop, 3 endstop during motion, 4 unknown command,
  5 motors disabled, 6 homing failed, 7 loss of communication. Errors 1, 4 and 5 concern a single command and do not persist.
- **free:** free places in the queue (the queue holds 1024 segments, i.e. about 2 s of motion).
- **executed:** counter of executed segments; from it the Pi knows which path is being drawn.
- **x, y, z:** position in steps.

## Motion segment

A segment lasts 200 ticks of a 100 kHz clock, i.e. 2 ms. For every axis it carries an increment: a number added on every tick
to the 32-bit counter of the axis. An overflow upwards is a step forward, downwards – a step back (2³² units = 1 step).
The counter starts at half a step and is not reset between segments. The increment is at most ±(2³¹ − 1), i.e. 50 kHz.

Both Y motors receive the same increment; they differ only during homing, when each stops on its own endstop.

## Loss of communication (watchdog)

While moving or homing, the Pico stops by itself (state "stopped", error 7 "loss of communication") if it receives no valid frame
for 0.5 s. The service on the Pi polls the state every 20 ms, so in normal operation the watchdog never fires.
It protects against an unplugged USB cable and a hung Raspberry Pi with a full queue (1024 segments are 2 s of motion).
The firmware has to do this independently of the Pi; after such a stop, KASUJ and homing are required.

## Underrun

If the queue empties right after a segment with motion, the Pico sets the underrun flag: the Pi did not keep up with feeding
and the machine stopped abruptly. A sequence that ends on purpose is closed by the service with one segment without motion.

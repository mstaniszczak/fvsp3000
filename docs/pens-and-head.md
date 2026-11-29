# Pens and head

Part of the [FVSP 3000 design notes](design.md). Tags: **[DECIDED]** · **[PROPOSAL]** · **[OPEN]** · **[DONE]**.

The head and the magazine are on hold until one real technical pen has been bought and measured.

- **[DECIDED]** The target is technical pens (Rapidograph type), as in the original drafting machines.
- **[DECIDED]** Rystor is out: the Polish maker has closed down, so there will be no parts or further pens.
- **[PROPOSAL]** Candidates: Rotring Isograph (refilled from a bottle, 13 widths) and Staedtler Mars matic 700 (0.13–1.0 mm, exactly the default set in the exporter; cap with a double seal, bottle or cartridges). First one pen for measurements: body diameter and length, cap type (push-on or screw-on), thread, how long the tip stays wet. The brand is chosen after those measurements.
- From reviews and forums: users more often praise Rotring for reliable flow and starting after a break, and Staedtler for its tight, sprung cap; there are also reports that fine Staedtler tips (0.13) clog, and that the Rotring body plastic is brittle. The descriptions suggest that the caps of both brands screw on, which means the magazine slots have to be sealed by their own pressure, and a sleeve screwed onto the cap thread is possible with both. Also worth considering: Rotring Rapidograph (capillary cartridge with a fresh helix at every change, less cleaning, higher running cost). Provisionally: Isograph, to be confirmed by measuring one of each.
- **[DECIDED]** Commissioning, homing and calibration with a cheap fineliner (Sakura Pigma Micron 03).
- **[PROPOSAL]** First technical pen: 0.35 mm.

Requirements that follow from technical pens:

- the holder keeps the pen perpendicular to the paper, within a few degrees at most,
- pressure from the weight of the pen alone, with a small added weight, no pressing spring,
- soft lowering at a controlled speed; a solenoid is out,
- **[DECIDED]** lift drive: a NEMA8 8HS12-0494H stepper homed on an endstop (TCST2103), an MG90S servo as fallback; the mechanism (MGN7 rail + belt loop, about 58 mm of travel) is the proposal below. A cam was dropped, because the pen sits too deep in its cap,
- drawing speed to start with: 10–30 mm/s,
- smooth paper or tracing paper; polyester film may hold poorly on the electrostatic table,
- the holder is designed for the body of a technical pen; a fineliner goes in through a sleeve.

## Gripper and screwing the caps [PROPOSAL]

- Gripper on the head: a fixed V-block and one jaw; a spring closes it, an MG90S servo only opens it through a cam (the servo works solely during a pen change, and on power loss the pen stays in the holder).
- Magazine: every slot is a rotating sleeve holding the pen's original cap. All slots are turned by one motor through a GT2 belt (pulleys on the same side of the belt, pressure rollers between them, so that they all turn the same way).
- Fixing the cap in the sleeve: the cap clip goes into a groove in the sleeve and blocks rotation, and, slipped over the sleeve wall (as over a pocket), it holds the cap upright; the sleeve bore centres the cap. Changing a cap takes no tools.
- Putting a pen away: the head places the pen in the cap and holds it against rotation, the magazine motor turns (first backwards to the start of the thread, then forwards), and the pen holder, floating vertically, follows the thread down. Picking up is the reverse.
- Magazine motor: a stepper from a Voron extruder (type to be confirmed), because the magazine does not move and mass does not matter. A low current while screwing on acts as a clutch (the motor loses steps instead of stripping the thread), a higher one for unscrewing. Of the two NEMA8 8HS12-0494H motors, one lifts the pen and the other is a spare.
- Electronics: a fifth stepper channel (STEP, DIR, a fifth TMC2209) and a servo PWM output; one UART line serves only four driver addresses, so the fifth driver needs a second UART line on the Pico.
- **[DECIDED]** Variant A: the caps rotate in the magazine, and the head has jaws opened by an MG90S servo. Variant B (bayonet, as on pick-and-place heads) was rejected as more complicated and less reliable.
- **[PROPOSAL]** Lift: a vertical MGN7 rail (about 110 mm, MGN7C carriage) on the head plate; on the carriage a light holder with a V-block and a sprung jaw, resting under its own weight on the carrier of a GT2 belt loop driven by the NEMA8 (about 58 mm of travel, TCST2103 endstop). The servo sits on the head plate, not on the holder (so it does not load the tip), and opens the jaw with a pusher only at the change height, because a pen screwed into its cap always stands at the same height. To be checked: friction of the MGN7 carriage against the mass of the pen, room for the servo in the model.
- Background from the geometry study: the pen sits about 40–45 mm deep in its cap (assumed), so a cam is not enough and a Z axis with about 50 mm of travel is needed; a jaw servo does not fit next to the pen (7 mm between the plate and the pen axis, neighbouring pens every 24 mm, the rear enclosure wall behind the pen); sleeves with caps only fit below 66 mm above the desk.
  - Variant A: the caps are turned by a motor in the magazine (as above); on the head a column over the X beam with two Ø4 rods, a light holder floating on a sled, the sled on a GT2 belt loop with the NEMA8.
  - Variant B (as on pick-and-place heads): a hollow-shaft NEMA8 travels vertically and turns the pen itself; the pen hangs on a bayonet seat (a ring with lugs on every pen, vertical play = float), with a lower guide bush; the caps stand still and the magazine has no drive; lifting by a second motor (belt or rack). Height about 260 mm, guide play at the tip about 0.1 mm.
- **[OPEN]** Whether the cap of the chosen pen screws on or pushes on (with a push fit the magazine motor is not needed); the torque needed to unscrew it; whether humidified parking is still needed in that case. To be checked on the purchased pen.

## Humidified parking

- **[DECIDED]** Parking is required from the start, not as an add-on.
- **[PROPOSAL]** A sealed chamber: the pen rests with the cone of its holder on a silicone ring.
- **[PROPOSAL]** A sponge at the bottom, 3–5 mm under the tip, not touching it.
- **[PROPOSAL]** A small reservoir with a wick feeding distilled water to the sponge; removable insert.
- **[PROPOSAL]** A strip of paper next to the parking for a test stroke after a pause.
- Parking away from the motors and the power supply (ink drops when warmed).

## Earlier pen changer ideas (replaced by variant A)

Until variant A was chosen, a passive magazine without its own drives was considered: a grooved sleeve glued onto the pen, sprung snap-in forks on the head, a platform floating on a mini rail (after the Voron Tap), slots made from factory caps pushed on from above, a lift drive with about 3 mm of play; plus the idea of screwing the sleeve onto the cap thread instead of gluing it. It was dropped because the caps of Rotring and Staedtler technical pens screw on according to their descriptions, and the head in that layout does not rotate the pen.

What still holds from that study (to be checked on the purchased pen):

- the cap needs a chamfer at its mouth or a slightly compliant mount, to forgive about 0.5 mm of position error,
- how long the tip stays wet in the cap alone; that decides whether the sponge and reservoir are needed at all,
- calibration of each pen's offset from the head axis,
- a 14-slot magazine in the strip behind the sheet (space reserved in the frame model).

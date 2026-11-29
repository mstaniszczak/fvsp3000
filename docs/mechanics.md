# Mechanics

Part of the [FVSP 3000 design notes](design.md). Tags: **[DECIDED]** · **[PROPOSAL]** · **[OPEN]** · **[DONE]**.

- **[DECIDED]** Cartesian layout: X axis on the gantry beam, Y axis driven by two motors (left and right). Not CoreXY.
- **[DECIDED]** Both sides of Y are homed independently on physical endstops, so the gantry can be squared.
- **[DECIDED]** GT2 belts, 6 mm wide; that width is enough for A2.
- **[DECIDED]** Side beams from **2040 V-slot** profile standing on edge, crossbars and the X beam from 2020. The belts are hidden in the profiles and run in vertical loops (modelled on the UUNA TEK iDraw plotters): the Y belt runs in the top slot of the side beam and returns through its **centre chamber** (a 2040 V-slot is hollow in the middle); the X belt runs in the top and bottom slots of the X beam. GT2 30T pulleys (belt runs 19 mm apart). The Y motors lie horizontally at the front of the frame, one per side. The crossbars join the side beams directly, profile to profile, in the lower side slots of the beams.

![Frame, front view](images/cad_frame_front.png)

![Frame, rear view](images/cad_frame_rear.png)

## Layout of the CadQuery scripts — `cad/` [DECIDED]

Every assembly lives in its own file. Each file opens on its own in CQ-editor (showing only its parts, in frame coordinates) and is imported by the frame:

| File | Contents |
|---|---|
| `fvsp_wspolne.py` | parameters `P`, colours, the `Czesc` (part) type, simple solids, `pokaz()`; no geometry |
| `fvsp_rama.py` | profiles, table, rails, gantry; builds the whole machine from the assemblies (`ZESPOLY`), checks, cut list, STEP |
| `fvsp_wsporniki.py` | printed parts: Y motor brackets, idler tensioners and slides, gantry brackets, belt clamps; STL export |
| `fvsp_naped.py` | motors, pulleys, idlers, belts |
| `fvsp_glowica.py` | head with a pen |
| `fvsp_magazynek.py` | pen test strip, pen magazine |
| `fvsp_zbiornik.py` | water tank, filler; STL export |
| `fvsp_obudowa.py` | enclosure; shows everything (frame + assemblies + enclosure), STL export |

A new assembly is a file with a `zbuduj(pisak_y, pisak_x)` function returning a list of `Czesc`, plus its name added to `ZESPOLY` in `fvsp_rama.py`. The drive, head and magazine still have simplified shapes.

Identifiers and comments in the scripts are in Polish; see the [glossary](glossary.md).

## Frame model — `cad/`

**[DONE]** Parametric CadQuery model, script version 0.16: `cad/fvsp_rama.py` (preview in CQ-editor), `fvsp_rama.step`, [`CUT_LIST.md`](../cad/CUT_LIST.md). All dimensions follow from a single parameter object; run from the command line, the script performs its checks and exports. Earlier iterations used 2040 beams with the belts beside them (0.12), 2020 beams with vertical Y motors at the rear (0.13) and side beams on printed spacers (0.14).

| Element | Solution in the model |
|---|---|
| Side beams | 2 × 2040 V-slot profile on edge, 500 mm |
| Crossbars | 3 × 2020 profile, 640 mm, between the beams, in their lower side slots; the table plywood rests on them |
| Frame joints | each crossbar end: an M5 × 35 screw through the side beam into the thread in the crossbar end face; plus 6 flat 2020 corner brackets under the table (no room for them at the rear right, where the tank sits) |
| Y rails | MGN12, 500 mm, with MGN12H carriages, on the outer faces of the beams, in the upper cell |
| X beam | 2020 profile, 646 mm; it travels **in front of** the pen |
| Head | **behind the beam**: the X rail (MGN12, 630 mm, short MGN12C carriage) sits on the rear face of the beam, the carrier reaches over the beam, with the X belt clamp under it |
| Y belt | upper run in the top slot of the beam (belt back 1 mm below the surface), lower run returns through the centre chamber of the profile; drive pulley ahead of the beam, idler in a tensioner behind its end |
| Y motors | two, **horizontal at the front of the frame**, across it, bodies pointing inwards |
| X belt | vertical loop around the X beam: upper run in the top slot, lower run in the bottom slot; idler in a tensioner on the right |
| X motor | travels with the gantry, behind the pulley at the left end of the X beam, above the left side beam; sticks out 20 mm beyond the frame |
| Table | 12 mm plywood, 636 × 478 mm (507 mm with the tab), with a 604 × 432 × 1.6 mm pocket for four PCB tiles; surface 44 mm above the desk |
| Feet | 12 mm, under the ends of the side beams |

| Overall dimension | Value |
|---|---|
| Width with the X motor | 719 mm (frame alone 680 mm) |
| Depth | 581 mm |
| Height with a pen | 179 mm |
| Drawing area | 584 × 410 mm |
| Clearance under the beam | 28 mm |

![Front corner: Y motor bracket and gantry bracket](images/cad_corner_front.png)

![Rear corner: idler tensioner](images/cad_corner_rear.png)

**Printed parts — `cad/fvsp_wsporniki.py` [PROPOSAL].** A separate assembly imported by the frame; `python fvsp_wsporniki.py` writes `wsporniki_stl/` (10 files). The frame is held together by aluminium and screws; the printed parts only carry the drive.

| Part | Design |
|---|---|
| Y motor bracket (2 pcs, 50 × 48 × 50 mm) | 6 mm wall with an opening for the NEMA17 boss and 4 × M3, screwed to both inner slots of the beam (2 × M5) and, with an apron, to the front face of the front crossbar (2 × M5); a 6 mm floor under the pulley closes it into an angle |
| Y idler tensioner (2 pcs, 25 × 47 × 41 mm) | 6 mm plate screwed to the end face of the side beam (2 × M5 into the tapped axial holes, heads recessed) with windows for both belt runs; a channel for the slide, a rear wall with an M4 screw |
| Idler slide (3 pcs, 17 × 24 × 24 mm) | fork with an axle (5 × 16 mm dowel pin) and a pocket for an M4 nut; ± 3 mm travel; the same part for Y and X |
| Left gantry bracket (70 × 48 × 76 mm) | wall at the Y carriage (MGN12H, 4 × M3, 20 × 20 mm pattern), shelf over the side beam, strip in front of the X beam (2 × M5 into its front slot), X motor wall closed into an angle by a rib |
| Right gantry bracket (74 × 48 × 64 mm) | like the left one, with an X idler tensioner channel (M4 screw from the outside) instead of the motor wall |
| Y belt clamp (2 pcs) and X belt clamp (1 pc) | a comb: the centre tooth goes into the profile slot between the belt ends, toothed fingers run from it in both directions **under** both belt ends (8 teeth each), and a bar above the belt presses it onto the teeth. **This is where the belt is joined.** The ends are slid into the comb from the side before it goes onto the profile; inside the slot the walls keep them from falling out. The Y clamp is screwed with 2 × M3 through the post of the gantry bracket (heat-set inserts), the X clamp with 2 × M3 from above to the head carrier |

**Belt tension.** Set by moving the idlers: an M4 × 25 screw through the tensioner wall pulls the slide with the idler. Y belt tension presses the tensioner against the end face of the beam and the motor bracket against the crossbar, so the screws are not loaded in shear.

**Strength.** Assumed belt tension is up to 50 N per run, i.e. up to 100 N per pulley. Stresses in the walls come out at 1–5 MPa against a print strength of 25–50 MPa, so stiffness and creep decide the dimensions, not fracture. A comb finger (5.6 × 2.3 mm) sees about 4 MPa at 50 N. Material: PETG, ASA or ABS, not PLA (the motors warm up to 50–60 °C and PLA creeps under constant tension); at least 4 perimeters, infill from 40 %. Print the clamps on their side so that the tooth profile lies in the layer plane.

**Lifting the frame (estimate).** The whole machine with enclosure and power supply weighs about 10 kg, of which the table and crossbars are about 5 kg. When the machine is lifted by the side beams, that weight hangs on six M5 screws in the crossbar end faces, about 8 N per screw, hundreds of times below their capacity; the corner brackets and the plywood screwed to the crossbars keep it square. Do not lift it by the enclosure or by the gantry.

To be measured before printing: the chamber of the purchased 2040 profile (the model assumes ± 6 mm around the axis), the MGN12 carriages, the motors, the idlers. Not designed yet: endstop mounts, cable routing to the gantry, head, pen magazine (waiting for a real technical pen).

Checks built into the script (all pass): drawing area, depth, rail reach, collisions in 13 gantry and head positions (printed parts as real solids), no unsupported parts, beam and head against parked pens, Y motors against the frame and the front crossbar, gantry against the Y motor cover, position of the lower Y belt run inside the profile chamber, X idler tensioner within the outline, X motor passing over the Y idler tensioner, electrode margin around the sheet, pocket in the board, distance of the pad holes from the crossbars.

**What the belts-in-slots redesign changed (0.12 → 0.15):**

- frame width with motors 765 → 719 mm, enclosure 837 → 791 mm;
- table 6 mm lower (50 → 44 mm), height with a pen 185 → 179 mm, side covers 124 → 110 mm;
- frame depth 535 → 581 mm, enclosure 598 → 633 mm (desk limit 640 mm): 42 mm goes to the Y motors at the front, the rest to the Y idler tensioners at the rear; dead zone at the front 96 mm;
- the Y motors stick out 18 mm above the table in the front corners, in front of the sheet;
- parts needed: 3 GT2 30T pulleys with a 5 mm bore, 3 idlers of the same diameter, 3 dowel pins 5 × 16 mm, 3 M4 × 25 screws with nuts; 20T pulleys do not fit;
- resolution: 30T means 60 mm per revolution, i.e. about 107 microsteps per millimetre (0.9° motors, 1/16 microstepping);
- **MGN12 rails instead of MGN9**: the mouth of a V-slot is more than 9 mm wide, so a 9 mm rail would sink into the slot, while a 12 mm rail sits on the flat edges of the face;
- the X rail has to be cut to 630 mm; with a long MGN12H carriage the frame would have to be about 20 mm wider, hence the short MGN12C;
- the Y rails work on their side (screwed to the vertical face of the profile).

## Printed enclosure — `cad/fvsp_obudowa.py` [PROPOSAL]

A ring around the frame, with no bottom and no lid over the table, printed on a Bambu Lab P2S (256 mm bed) in 12 segments that are glued into four sub-assemblies (left side, right side, front, rear). The script imports the frame from `fvsp_rama.py` (parameters `P`, parts from `zbuduj()`, preview via `pokaz()`), so the enclosure follows frame changes. In CQ-editor every segment and every frame part is a separate object; `ROZSUNIECIE` explodes the segments. The print list is in [`ENCLOSURE.md`](../cad/ENCLOSURE.md).

- Size 791 × 633 × 110 mm (version 0.19), 3 mm wall. The height of the covers is set by the X motor (top 103 mm above the desk) plus 4 mm of clearance and the wall; the power supply standing on edge needs 107 mm in the bay. The depth is 7 mm short of the desk limit; the reserve that could be recovered is the sill and the slope of the front (about 30 mm).
- Sides: covers shaped like an inverted L (wall + roof) over the side beams, the X motor path and the gantry ends; open towards the table, because the beam passes there. Both sides are alike (the right one could be about 7 mm narrower).
- **[DECIDED]** Front: a console with a 65° sloped face and a 4 mm sill. The front shelf runs across the full width over the Y motors (69 mm above the desk, 25 mm above the table), without separate boxes for the motors, and steps down to the table with the sill. The slope is 72 mm long, so a 2.42" display fits with room to spare. The front is put on from above, because the shelf and the sill wrap around the Y motors.
- **[DECIDED]** Built-in 24 V power supply, electronics inside the enclosure. Electronics bay: the left cover is widened by 58 mm outwards; the former outer wall becomes the partition between the bay and the X motor path. The bay is 55 mm wide inside, about 580 mm long and 106 mm high.
- **[PROPOSAL]** In the bay, from the front: a board with the Raspberry Pi, Pico, drivers and converter (Y 20–200), the table HV supply in an insulated box (Y 205–270; a 72 × 56 mm board on edge and the CCFL inverter), an LRS-150-24 power supply on edge against the partition (Y 350–509; inserted from below, because the window is 85 mm high and the supply 97 mm), an IEC C14 mains inlet with switch and fuse in the rear wall. Three cable passages at the bottom of the partition (the wires go under the side beam to below the table). For now these are reserved volumes and openings; the mounts follow once the parts are chosen.
- **[DECIDED]** Access to the bay from the left: three service windows (one per segment, 85 mm high – access to terminals and electronics) with removable covers flush with the wall. A cover has a tongue at the top that goes behind the wall into a channel under the roof, and one lug at the bottom with an M3 screw into a heat-set insert (5.5 mm above the desk, Allen key); at the sides it rests on strips. The rear cover has ventilation slots.
- **[DECIDED]** Rocker switch (11 × 31 mm cut-out): in the rear wall of the bay, horizontal, above the IEC inlet (95 mm above the desk); the covers carry no fittings. It switches the 24 V side; the mains is cut by the switch in the IEC inlet.
- **[DECIDED]** LAN socket: an RJ45 keystone coupler in the rear wall of the bay, below the IEC inlet (centre 20 mm above the desk, 14.9 × 16.3 mm opening with latch recesses – to be measured on the actual coupler). A short patch cord runs from the inside to the Raspberry Pi.
- Display: in the left corner of the sloped front, ahead of the electronics bay.
- **[OPEN]** Lettering on the enclosure: the name "FVSP 3000" with the expansion "Flat Vintage Sand Plotter" (see [`logo/`](../logo/)). Position and technique to be decided.
- Consequences: the width is 791 mm, there is 230 V inside the enclosure, so a bottom plate is needed under the bay, and the bay has to be separated from the water and from the table high voltage.
- Rear: a wall with a shelf at the top and a cable passage.
- Lap joints: a 2 mm flange on the inside goes 10 mm into the neighbouring segment, 0.2 mm glue gap.
- The sub-assemblies are not glued to each other: the side roofs reach over the gantry beam, so a complete ring could not be put on or taken off. The sides slide onto the frame from the left and right, the rear from behind, and the front is put on from above (it sits on the corner flanges of the sides).
- Mounting to the frame: brackets (a 6 mm foot against the profile and a horizontal shelf above the screw, on the front with a rib on top; empty under the shelf so an Allen key can turn), M5 screws at the height of the crossbar axis (22 mm above the desk). Sides, 3 each: the same M5 × 35 screws that go through the side beam into the crossbar end face and join the frame. Front 6 and rear 6: a screw with a T-nut in the crossbar slot. 18 horizontal screws in total, no holes in the walls; access from below with the plotter tilted.
- `python fvsp_obudowa.py` writes `obudowa_stl/`, `fvsp_obudowa.step` and `ENCLOSURE.md`, and checks print sizes, collisions with the frame in 12 gantry positions (none) and whether every sub-assembly can be slid onto the frame.
- To be measured: the OLED module (screen position on the board), the switch (wall thickness for the latches, depth).
- A switch with a 12 V backlight needs a series resistor on 24 V, or a 24 V version. It is not suitable for switching 230 V.

## Service strip (behind the sheet, along the width)

- **[DECIDED]** The pens park **behind the sheet**, at the rear edge, not at the front: tall pens cannot be knocked by a hand there. This requires the head to sit behind the beam; the beam then always travels in front of the pen and never reaches the magazine.
- **[DECIDED]** Y motors at the front of the frame, horizontal, one per side. The X motor travels with the gantry above the left side beam.
- **[DECIDED]** Water tank under the table board, in the rear right corner of the frame, entirely within the height of the 2020 profile. The space behind the rear crossbar stays free for enclosure mounts.
- **[PROPOSAL]** Printed tank (`cad/fvsp_zbiornik.py`): tub 134 × 164 × 15.5 mm, about 200 ml to the MAX level, with posts for 12 M3 screws; a 3 mm lid with a 1.7 × 1.4 mm groove for a gasket of 1.75 mm TPU filament. Two mounting lugs (rear crossbar, side beam; M5 into the profile slots) and two hose spigots in the left wall (lower: water, upper: vent). The inside of the tub is to be coated with a liquid waterproofing membrane.
- **[PROPOSAL]** Refilling: a filler, i.e. a printed 30 × 27 mm cup with a plug, screwed behind the rear crossbar to the right of the magazine, top flush with the table. A hose joins the lower tank spigot to the spigot under the cup – communicating vessels, so water is poured into the cup and the level in the cup shows the level in the tank (MAX mark). A second hose joins the upper spigot to the vent tube in the cup. A wick to the sponge under the pen slots can also be led out of the cup.
- The nearest opening with a high-voltage wire is 16 mm from the tank wall – route the hoses away from the HV wires.
- **[DECIDED]** The table plywood has a tab at the rear left for the pen test strip (X 26–280 mm, up to Y 555 mm, i.e. 254 × 29 mm behind the rear crossbar). The tab has a 1.6 mm pocket with the `fvsp_esc_pasek` electrode board, 204 × 27 mm, so the strip is held electrostatically just like the sheet; pads from below, Ø10 mm holes in the plywood.
- **[DECIDED]** Magazine for 14 pens (the same in the frame model and in the software).
- **[PROPOSAL]** Strip layout from the left: pen test strip 200 × 25 mm, magazine of 14 slots at a 24 mm pitch (X axes from 298 to 610 mm). Strip axis 24 mm behind the rear edge of the paper, strip depth 28 mm.
- Cost: a 96 mm dead zone at the front (Y motors with their cover, and the parked gantry when the pen is at the front edge of the sheet).

**X motor at the magazine.** At the magazine and the pen test strip the X motor (travelling with the gantry) moves over the Y idler tensioner and clears it by 7.9 mm. The X motor ends 0.4 mm short of the head envelope in the leftmost position and 2.4 mm short of the X rail.

In the model the service strip and the head envelope are reserved volumes, and the head and the X belt carrier have simplified shapes. Still to be designed: endstop mounts with flags, cable routing to the gantry, mounts in the electronics bay, head and magazine.

## Is a 2020 profile enough for the beam

**[DECIDED]** The X beam is a **2020 V-slot** profile, 646 mm. The X belt runs in a vertical loop in the top and bottom slots of the beam, the X rail sits on the rear face, and the X motor travels with the gantry.

Estimate for a 2020 beam spanning 700 mm (the real span is 646 mm, so with margin), with a 0.3 kg head (second moment of area assumed at about 0.7 cm⁴):

| Load | Deflection |
|---|---|
| Head in the middle, vertical | approx. 0.04 mm |
| Self-weight of beam and rail, vertical | approx. 0.06 mm (constant) |
| Head inertia at 2 m/s², horizontal | approx. 0.01 mm |
| Twist from a pen 40 mm in front of the beam | approx. 0.02–0.06 mm at the tip |

These are estimates; the torsional stiffness of the profile is assumed with a large uncertainty. Vertical deflection does not matter, because the pen works under its own weight and follows the paper. The rail screwed to the beam stiffens it further.

## Motors

| Motor | Qty | Data | Use |
|---|---|---|---|
| NEMA17 17HM19-1684S | 3 | 0.9°, 1.68 A, approx. 44 Ncm | X, Y-left, Y-right |
| NEMA8 8HS12-0494H | 2 | 1.8°, 0.49 A, double hollow (through) shaft | **[DECIDED]** one for the pen lift, the other spare |
| NEMA8 JK20HS30-0604 | 1 | 1.8°, 0.6 A, 1.8 Ncm, body 20 × 20 × 30 mm | spare (earlier pen-lift candidate) |
| stepper from a Voron extruder | 1 | type to be confirmed | **[PROPOSAL]** rotating the caps in the magazine |
| servo MG90S | 1 | | **[PROPOSAL]** opening the gripper jaw; fallback for the pen lift |

A GT2 30T pulley gives about 107 microsteps per millimetre at 1/16 microstepping (0.9° motors). That is resolution, not accuracy.

# Amazing Hand – generic: one set of parts for left and right

This folder is what this fork adds to the [Amazing Hand](https://github.com/pollen-robotics/AmazingHand) by
**Pollen Robotics**. All credit for the hand itself goes to them.

![Overview](export/renders/Hand_generic_overview.png)

## Why

The original hand has separate parts for the left and the right hand (`R-`/`L-Hand_Plate`, `Palm_Shell`,
`Top_Shell`, `Wrist_Interface`), so there are two models to keep up to date and to print. We made the hand
**generic**: **one set of parts builds both a left and a right hand.** The side is chosen only by

1. the seat the thumb is plugged into, and
2. one setting in the software.

## What changed

- **Finger modules: unchanged.** The same module sits at all four places (three fingers and the thumb).
- **Symmetric finger row.** The middle finger sits on the hand axis, the two outer fingers are mirror images of each
  other (each tilted 6° outward). To get there, the original is turned by 6° and the whole hand is lifted by 3.4 mm.
  **Index finger, middle finger and thumb keep exactly their original positions relative to each other**, so the
  thumb–index and thumb–middle grips stay the same.
- **Generic hand plate:** made from `R-Hand_Plate`: turned, cut at the centre, index half mirrored, new vertical feet.
- **Generic wrist base** (replaces `Wrist_Interface`): centring spigot Ø 49, bolt circle Ø 42 with 6 × Ø 2.4 in
  pairs at 0°/120°/240° (the original pattern turned by 30°, so it is mirror-symmetric; the `SO-ARM_Interface`
  still fits), cable hole Ø 20 in the centre, **two thumb seats**, and two rails at the back for a small **bus
  distributor board** (see below).
- **Re-pluggable thumb.** The thumb is the same finger module. The free seat gets a cover. The cover is the same part on
  both sides.
- **Generic shells.** Palm shell and back shell are made from `R-Palm_Shell` / `R-Top_Shell`: turned with the hand, the
  +y half mirrored, so the palm shell has **two thumb windows** and fits both hands. Above z 14 mm they are the original
  surfaces. Below, the bottom is new (the original would stand crooked after the 6° turn): a vertical rim and a lip
  under the wrist base as in the original; the palm shell is held by 4 screws from below, the back shell by 2 bosses with
  screws from the back.
- **Window cap.** The free thumb window is closed by a cap that is **flush** with the shell (it continues the shell's
  outer surface, gap 0.3 mm all around). It has a plug in the window and a lip behind it; the lip sits in a rebate that
  **both** windows get, so the shell stays one part. The cap comes as a **mirrored pair** (right hand / left hand): the
  shell around the window is curved and not mirror-symmetric (up to 4.7 mm off), so one cap for both sides would stick
  out or leave gaps. It is the only side-specific part.
- **Window wall straight.** In the original the window gets narrower towards the inside. The cap is put in from the
  inside, so its plug must pass the narrowest point; the window wall is therefore straight (in the insertion direction)
  down to the rebate. Otherwise the gap outside would be 0.5–1.1 mm.
- A finger module on the left side is the same module **rotated, not mirrored**: servo 1 and servo 2 swap sides. The
  software handles this (see below).

## Left and right in software

See [`generic_hand.toml`](generic_hand.toml).

- Servo IDs belong to the **place**, not to the finger: outer +y 1/2, middle 3/4, outer −y 5/6, thumb 7/8.
  The right hand therefore has exactly the original IDs (index 1/2, middle 3/4, ring 5/6, thumb 7/8).
- **Right:** index = outer +y, ring = outer −y, commands as in the original demos.
- **Left:** index = outer −y, ring = outer +y, **motor1 = −a2, motor2 = −a1** (swap and negate). This is the same rule
  the original demo uses for its left hand.
- Moving the thumb to the other side needs **no new IDs**, and the calibration stays valid, because the module moves
  as a whole.
- Limits taken from the original demos: each servo ±90°, flex −43…+90°, spread ±47°.

## Checks (Fusion 360, interference in mm³)

| Check | Result |
|---|---|
| Hand plate / wrist base vs. their own mirror image | 0.0 / 0.0 |
| Fingers vs. hand plate | 0.14 / 0.05 / 0.05, same as the original (0.14 / 0.04 / 0.04) |
| Thumb (right and left) vs. hand plate, wrist base, cover | 0 |
| Two thumbs at the same time | not possible (9.6), only one thumb by design |
| Floor of the thumb servo pocket | 1.0 mm, as in the original |
| Shells, wrist base, hand plate, cover, window cap vs. each other | 0 (wrist base / hand plate 0.13: touching faces) |
| Shells and window cap vs. all five module places (incl. the thumb of the other side) | 0 |
| Every part one solid; STL files watertight | yes |
| Shells: +y half vs. −y half | palm shell 7 mm³ (spread over the whole shell: spline rounding), back shell 0 |
| Window cap: gap outside / play outwards / play inwards (onto the cover) | 0.30 mm / ~0.15 mm / ~0.25 mm |
| Distributor rails, board and the room for its parts vs. all parts and all five module places | 0; back shell still comes off to the back |

Volumes (mm³): palm shell 28 298, back shell 22 879, wrist base 37 741, hand plate 31 975, cover 2 852, window cap 3 485.

## Materials

| Part | Material |
|---|---|
| **Palm shell** | **Flexible (TPU, Filaflex 82A), like the original palm shell.** It wraps around the hand plate and the wrist base, so a rigid print cannot be put on: in Fusion, moving it by just 1 mm in any direction hits the hand plate or the wrist base. Like in the original, it is pulled over the thumb. |
| Back shell | PLA (comes off to the back) |
| Window cap, hand plate, wrist base, thumb seat cover | PLA |

Print settings: see Pollen's [3D printing tips](../docs/AmazingHand_3DprintingTips.pdf). The wrist base needs supports
(thumb seats, and the distributor rails stick out 4 mm over its back edge).

## Assembly note

Put the window cap into the free window **from the inside** before the palm shell goes on. Its lip sits in the
rebate; below, it rests on the thumb seat cover, so it can move neither in nor out.

## Bus distributor inside the hand

In the original, the 8 servo cables leave the hand at the back and go to a chain of small hub boards outside the hand
(a small board inside the hand is on Pollen's to-do list). Here the cable hole in the wrist base is partly covered by
the thumb servo and the seat cover; what is left is about as much as a Ø 10 hole: enough for 3 wires, not for 8 servo
cables. So the distributor goes **inside the hand**, and only **3 wires (GND, 5 V, data)** go to the arm.

![Distributor board in its rails, seen from the back with the back shell off](export/renders/Hand_sym1_R_verteiler.png)

- **Board:** perfboard **40 × 40 × 1.6 mm** (cut from a common 50 × 70 board) with 9 servo connectors (8 servos + input),
  all in parallel. It stands upright at the back of the wrist base, between hand plate and back shell
  (x −28.9…−27.3, y ±20, z 18.5…58.5).
- **Parts on the back of the board** (towards the back shell), at most **6 mm** high and within **±18 mm** of the centre
  (the rails cover the edges). With the back shell off you reach every connector.
- **Rails:** part of the wrist base, so no extra part and no screws. Slot 1.9 mm wide (0.15 mm play per side); the board
  edge goes 1.8 mm into each rail and stands on a step at z 18.5.
- **Assembly:** slide the board into the rails from above **before** you screw hand plate and wrist base together.
  Afterwards the hand plate holds it at the front and the finger modules from above (4 mm play, it stays in the rails).

## Status: work in progress

- **Not printed or tested yet.**
- The front thumb screw exits inside the centring spigot (head in the Ø 34 bore). It still has to be checked against
  the arm flange.
- To move the thumb, take the hand off the arm (all screws come from below).
- Size unchanged: about 170 mm from the flange to the finger tips.

## Files

| File | What |
|---|---|
| `cad/step/`, `cad/stl/` | `AmazingHand-generic_` + `Hand_Plate`, `Wrist_Base`, `Thumb_Seat_Cover`, `Palm_Shell`, `Back_Shell`, `Window_Cap_Right_Hand`, `Window_Cap_Left_Hand`. Exported in assembly position (hand coordinates, mm); turn them for printing in your slicer. All other parts (finger modules): the original files in `/cad` |
| `hand_analyse.py` | Python (numpy, Pillow). Reads only the original STL and MuJoCo data of this repository and computes the layout, including the shell contours for the new bottom → `export/hand_layout.json`, `export/hand_analyse.json` |
| `hand_build.py`, `hand_schalen.py`, `hand_verteiler.py`, `hand_shots.py`, `hand_export.py` | Fusion 360 scripts that build the generic parts from the original STEP files (`hand_schalen.py`: shells and window cap, `hand_verteiler.py`: distributor rails and a placeholder board, both run by `hand_build.py`), check them, take the images and export STEP/STL. Run inside Fusion: `HAND_DIR = '<path>/generic'; HAND_DAUMEN = 'R'  # or 'L'` and then `exec(open(HAND_DIR + '/hand_build.py', encoding='utf-8').read())` (about 80 s) |
| `hand_lauf.py` | Runs `hand_build.py` in steps of ~20 s, for script runners with a time limit (e.g. an MCP bridge); see the header of the file |
| `export/` | Layout, check results (`hand_sym1_result.json` right, `..._L.json` left), images |

Coordinates (mm): origin at the centre of the underside of the wrist base, z = hand axis towards the fingers,
x = palm (+) / back (−), y = across (+ = thumb side of the right hand). Code comments are in German.

## License

- Mechanical design: [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/), like the original. Based on the
  Amazing Hand by Pollen Robotics. The changes are listed above.
- Code: Apache 2.0, like the rest of this repository.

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
  still fits), cable hole Ø 20 in the centre, and **two thumb seats**.
- **Re-pluggable thumb.** The thumb is the same finger module. The free seat gets a cover. The cover is the same part on
  both sides.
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

## Status: work in progress

- **Not printed or tested yet.**
- Shells (`Palm_Shell`, `Top_Shell`) are still the left/right originals; generic shells will follow.
- The cover is a placeholder.
- The front thumb screw exits inside the centring spigot (head in the Ø 34 bore). It still has to be checked against
  the arm flange.
- To move the thumb, take the hand off the arm (all screws come from below).
- Size unchanged: about 170 mm from the flange to the finger tips.

## Files

| File | What |
|---|---|
| `cad/step/`, `cad/stl/` | `AmazingHand-generic_Hand_Plate`, `AmazingHand-generic_Wrist_Base`, `AmazingHand-generic_Thumb_Seat_Cover` (placeholder). Exported in assembly position (hand coordinates, mm); turn them for printing in your slicer. All other parts: the original files in `/cad` |
| `hand_analyse.py` | Python (numpy, Pillow). Reads only the original STL and MuJoCo data of this repository and computes the layout → `export/hand_layout.json`, `export/hand_analyse.json` |
| `hand_build.py`, `hand_shots.py` | Fusion 360 scripts that build the generic parts from the original STEP files and check them. Run inside Fusion: `HAND_DIR = '<path>/generic'; HAND_DAUMEN = 'R'  # or 'L'` and then `exec(open(HAND_DIR + '/hand_build.py', encoding='utf-8').read())` |
| `export/` | Layout, check results (`hand_sym1_result.json` right, `..._L.json` left), images |

Coordinates (mm): origin at the centre of the underside of the wrist base, z = hand axis towards the fingers,
x = palm (+) / back (−), y = across (+ = thumb side of the right hand). Code comments are in German.

## License

- Mechanical design: [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/), like the original. Based on the
  Amazing Hand by Pollen Robotics. The changes are listed above.
- Code: Apache 2.0, like the rest of this repository.

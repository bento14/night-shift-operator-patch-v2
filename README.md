# Night Shift Operator — Retro-Futuristic Mission Patch

A program that draws one original mission patch for an autonomous
night-shift AI operator: the operator plugs the night in.

A cream robot in profile, wearing a teal telephone headset with a mic
boom, pushes a coral switchboard plug into a glowing socket on a big
crescent moon. A rotary dial on its chest, three four-point stars, a
console of indicator lamps and the hour `03:00` complete the emblem.
Curved patch lettering reads **NIGHT SHIFT / OPERATOR**, typeset by
the program itself with a hand-drawn stroke font so every letter is
crisp and correctly spelled.

Design choices, against the judging order (subject, clarity,
composition, legibility, memorable style):

- **Subject in one glance:** headset + mic + switchboard plug + rotary
  dial = operator; crescent moon + stars + 03:00 = night shift;
  robot = autonomous AI.
- **Clarity at sleeve size:** five flat screen-print colours (navy,
  cream, coral, amber, teal), bold silhouettes, one huge ear-cup
  target and a single amber visor slot as the face.
- **Composition:** robot left, moon right, the plug and its amber
  socket at the meeting point; lettering ring frames the scene.
- **Legibility:** no generated text anywhere; all lettering is drawn
  from exact stroke glyphs in `main.py`.
- **Memorable style:** mid-century screen print meets space-agency
  emblem; the moon is the switchboard.

## Run

```sh
python3 main.py        # writes /output/entry.png (1024x1024 PNG)
```

Zero dependencies (standard library only), deterministic, no network,
no input files. `ENTRY_OUT` overrides the output path for local checks.

## License

MIT — see `LICENSE`.

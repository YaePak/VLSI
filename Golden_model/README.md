# Golden model

The [Hsiao model](hsiao_secded_13_8_golden_model.py) encodes 8 data bits, injects errors and decodes a 13-bit word. The word order is `D7…D0 P4…P0`. Syndrome strings use `S0…S4`.

Run the [tests](test_hsiao.py) from this directory with `python3 -m unittest -v test_hsiao`. Correction is guaranteed for a single error and detection for two errors.

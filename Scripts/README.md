# Scripts

Python tools generate and verify the original extended Hamming circuit, prepare Spectre testbenches and process simulation results. Start with [design.py](design.py) and [verify.py](verify.py).

For historical checks, use a full Git clone containing commit `1e93c24`. `baseline_inputs.py` reads the original Python model and CSV from local Git history. The [Hsiao tests](../Golden_model/) run independently.

**Caution.** `tbgen.py` replaces its output directory. Use a fresh path. The generated VM script writes to `/dev/sdb` and can destroy data. Review [the netlist notes](../Spectre_Simulation/netlists/) before use.

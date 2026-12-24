# netlists

Spectre `.scs` files and JSON inputs describe cell, block and system tests for the original circuit.

**Data loss risk.** The VM export step in `run_sim.sh` uses `sudo dd` to overwrite `/dev/sdb`. Remove that step before running on another system. Check the model and working paths for your Cadence installation.

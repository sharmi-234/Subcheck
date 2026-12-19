# SubCheck

Automated validation of eSim IC subcircuits using ngspice.
Instead of checking waveforms by hand, SubCheck generates a test
circuit, simulates it, and reports PASS/FAIL for every input case.

## What it does
- Takes an eSim subcircuit (`7485.sub`, a 4-bit magnitude comparator)
- Auto-generates a test circuit covering all 2048 input combinations
  (4-bit A, 4-bit B, 3 cascade inputs)
- Runs it in ngspice and compares outputs with the expected truth table
- Prints the failing inputs, expected output and actual output
- Injects faults into the IC and checks whether the tool catches them
- Writes `report.html`, `results.csv`, `faults.csv`
- Runs automatically on every push using GitHub Actions

## Results
| Check | Result |
|---|---|
| Original 7485 | 2048/2048 PASS |
| Fault injection (25 gate-type faults) | 25/25 caught |
| Faulty 7485 (`d_nor` changed to `d_or`) | 496/2048 PASS, GitHub Actions fails |

Truth table verified against the TI SN74LS85 function table (SDLS123),
including all cascade-input cases.


## Files
| File | Purpose |
|---|---|
| `7485.sub`, `3_and.sub`, `4_and.sub`, `5_and.sub`, `c_gate.sub` | eSim subcircuits under test |
| `subcheck.py` | Generates the test circuit, runs ngspice, checks results |
| `report.py` | Fault injection and HTML/CSV report |
| `.github/workflows/subcheck.yml` | Automatic check on every push |

## How to run
Requires Python 3 and ngspice.

    python3 subcheck.py
    python3 report.py

## Limitations
- The expected truth table is currently inside `subcheck.py`
  (a separate spec file is planned)
- Faults injected so far change gate types only
  (stuck-at and wrong-connection faults are future work)
- The 7485 model uses digital (XSPICE) gates, so this checks
  logic behaviour, not analog voltage levels or timing

## Future work
- Spec file input for new ICs
- More faults (stuck-at, wrong connections)
- Sequential ICs (7474, 7490)
- Dashboard for the whole library

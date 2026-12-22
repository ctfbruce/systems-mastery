# Checking SystemVerilog on Linux

The circuit exercises use Icarus Verilog locally. You can read the lectures and work on other subjects without installing Icarus. Simulation needs the same Bubblewrap, user namespaces and `prlimit` support as the C exercises. No board, cloud account or language model is involved.

## Set up once

On a Debian or Ubuntu machine with the app prerequisites installed, run these commands in the repository.

```sh
./tools/install-iverilog
python3 -B -m unittest -v tests.test_hdl_runner
```

The helper downloads `iverilog` through the configured apt repositories and extracts the package to `~/.local/opt/systems-mastery/iverilog`. It requires no root access, leaves an existing copy alone and makes no PATH edits. It relies on the host having the package's shared libraries. If a library is missing, use your distribution's package manager to install `iverilog` with dependencies. The app also recognizes a normal installation with `iverilog` and `vvp` in the same binary directory and the matching `ivl` backend under the installation prefix. A discoverable PATH installation takes precedence.

The exercises have been tested with Icarus 12.0. The test suite skips real simulations when tools are missing. Check that the simulation tests run and pass. If the isolated runner cannot start, check Bubblewrap and user namespaces. The app never runs the submission outside the sandbox. Retry after installing the tools. No network is needed for subsequent simulations.

## Read a result

The editor holds a module named `dut` and any helper modules it instantiates. Keep the named ports and widths shown in the starter. For design work, the app supplies the testbench, clock, input sequence and recorder. In the last S111 lab you write the stimulus and checker. The runner supplies the clock, reset and 12 devices. Use plain SystemVerilog design code. Preprocessor directives, escaped identifiers, quoted strings and system calls are excluded. The expressions `$bits`, `$clog2`, `$signed` and `$unsigned` are available.

For a manual run, enter one row per vector or clock cycle. Write one unsigned number per input in the listed order, omitting the automatically driven `clk`. You can use decimal, `0x` hexadecimal and `0b` binary. For example, a circuit with inputs `rst`, `enable` and `d[3:0]` could receive these three rows.

```text
1 0 0
0 1 0xA
0 0 0b0011
```

For an enabled register, those edges clear the register, load ten and hold ten. During grading, inspect the first differing output. An `x` bit is unknown and a `z` bit has high impedance. Check whether reset initializes the state and whether every branch drives the output. A discrepancy **before the edge** means the output changed while the old value should still be held.

## Check the implementation

The [S107 parity lab](http://127.0.0.1:8731/#steps/bridge-s107-parity) simulates all 256 inputs before invoking Icarus with `-S -t blif` in isolation. The runner inspects the resulting netlist, counts XOR levels and applies the stated register and gate delays. Two circuits can compute the same parity and differ in the longest path. **Try signals** checks values. **Run & check** also checks the timing budget. The lab assumes two-input XOR gates and fixed wire delays. The estimates are specific to this model.

The [S111 testbench](http://127.0.0.1:8731/#steps/bridge-s111-testbench) checks whether the submitted logic exercises every request and reports faulty responses without rejecting correct devices. Explain which faults the tests could miss. Simulated coverage is bounded by the set of devices and observations.

## Author a check

In a lesson, `inputs` and `outputs` are ordered lists of `(name, width)` pairs. Use up to 32 ports, widths 1–32 and 1–4096 rows. Each row lists unsigned input values followed by expected output values in port order. Keep reset explicit. Set `seq=True` to add the clock and advance one rising edge per row. The bench drives inputs while the clock is low and samples after nonblocking updates. For registered outputs set `hold=True` to check the previous sample just before each subsequent edge as well. Omit that option when any output can respond combinationally to a new input.

The [runner](../hdl_runner.py) compiles with `-g2012` and launches `vvp` in a second isolated process. CPU, wall time, memory and file sizes are bounded. The simulator receives only the inputs. Python checks the recorded samples against the reference vectors. The score counts all rows. Stored results include up to 12 examples ending at the first mismatch, with up to 32 waveform samples around it.

A pass demonstrates observable behavior on the supplied vectors. Outside the dedicated S107 lab, the simulation checks do not synthesize the submission. Timing closure and formal proof each need a separate check. Keep this local to one learner, like the rest of the platform.

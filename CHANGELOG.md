# Changelog

## 0.1.0

First release. Experimental: commands, options and the receipt format may change before 1.0.

- Race a Blood program against the Rust, Python or Node.js version it replaces, on your own machine.
- Every program gets the same CPU, memory limit and input. If the outputs differ by one byte, there is no result.
- Measures time, CPU time, peak memory, binary size and WebAssembly size.
- Calls a tie a tie: results inside the noise are reported as "too close to call".
- Writes an HTML report, a Markdown table and a JSON file with every sample.
- Six built-in examples in all four languages, a guided mode, and a skill for coding agents.
- Runs offline in a locked-down container once its one-time setup is done.

Uses Blood 0.0.30, Rust 1.101, Node.js 26 and Python 3.14. Blood is early pre-alpha with no backward compatibility before 1.0, so results can change with every Blood release. Needs Docker. Works on Windows, macOS and Linux, on Intel, AMD and Arm chips. Arm support is new: it has been tested on a real Arm Linux machine, but not yet on an Apple silicon Mac. Reports from Macs are welcome.

# Changelog

## 0.1.0

First release.

- Race a Blood program against the Rust, Python or Node.js version it replaces, on your own machine.
- Every program gets the same CPU, memory limit and input. If the outputs differ by one byte, there is no result.
- Measures time, CPU time, peak memory, binary size and WebAssembly size.
- Calls a tie a tie: results inside the noise are reported as "too close to call".
- Writes an HTML report, a Markdown table and a JSON file with every sample.
- Six built-in examples in all four languages, a guided mode, and a skill for coding agents.
- Runs offline in a locked-down container once its one-time setup is done.

Uses Blood 0.0.28, Rust 1.93, Node.js 22 and Python 3.14. Needs Docker. Works on Windows, macOS and Linux, on Intel, AMD and Arm chips. Arm support is new and has been tested under emulation; reports from real Arm machines are welcome.

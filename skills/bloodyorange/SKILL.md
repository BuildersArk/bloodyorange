---
name: bloodyorange
description: Race a Blood program against the Rust, Python or Node.js version it replaces, on the user's own machine, and report time, memory, binary size and WebAssembly size. Use when someone asks whether a Blood port is faster or smaller, wants to benchmark Blood code, or wants a shareable benchmark report.
---

# bloodyorange

Compiles and races the same program in several languages inside an offline Docker container, on one CPU. It shows no speed numbers unless every program prints exactly the same bytes.

## Before you start

- Needs Docker running and Python 3.9+. Works on Windows, macOS and Linux, on Intel, AMD and Arm.
- Run it as `bloodyorange` if installed, otherwise `python bloodyorange.py` from the project folder.
- The first run downloads the compilers and builds an image of about 3 GB, which takes several minutes. Tell the user before starting it.

## 1. Prepare a folder

```text
myport/
  port.blood     exactly one
  original.py    at least one of .rs, .py, .js; at most one per language
  input.txt      what every program reads
  about.txt      what to call it on the report
```

`about.txt`:

```text
title: Invoice sorter
description: Sorting algorithm (merge sort): sorts 1 million invoices by date
```

Every program must:

- be a single file that reads **stdin** and writes its answer to **stdout**
- print identical bytes, including line endings, number formatting and the order of equal items
- do without files, network or arguments (the container blocks the network)
- use only the libraries available: Blood `std` and `regex`; Rust `regex`, `serde`, `serde_json`; standard library for Python and Node.js

The Blood file needs a `namespace NAME` line and a `main`. See `examples/*/main.blood` for working programs.

To measure one function, wrap it in a small program that parses stdin, calls it and prints the result. Use the same wrapper logic in each language.

## 2. Make it a fair race

- Same algorithm and same work in every language. Don't tune only the Blood side.
- Use an input large enough that the fastest program takes at least 50 ms. Below that, start-up time dominates.
- Use realistic data. Don't pick an input because Blood wins on it.

## 3. Run it

```sh
bloodyorange run path/to/myport
```

Never run with no arguments: that mode asks questions and needs a person. Keep the default 12 rounds for any result you report. Use `--runs 3 --warmup 0 --no-wasm` only to check that everything works.

Don't run other heavy work at the same time.

## 4. Read the result

The path to `report.html` is printed last. `receipt.json` is in the same folder:

| Field in `rows[]` | Meaning |
|---|---|
| `lang`, `wall_ms`, `rss_mib`, `binary_kib` | language, median time, peak memory, native binary size |
| `wasm_gzip_kib`, `wasm_kib`, `wasm_error` | WebAssembly size, or why there isn't one |
| `vs_blood.median` | above 1: Blood was that many times as fast; below 1: Blood was slower |
| `vs_blood.p10`, `vs_blood.p90` | if these fall on both sides of 1, it is too close to call |

## 5. Tell the user

- Say it plainly when Blood lost or it was too close to call.
- Give the numbers with their limits: one machine, one input, one CPU, start-up included.
- Say that bloodyorange is experimental and Blood is early pre-alpha, and name the Blood version from the receipt. The result may not hold for the next release.
- Reports contain file names, the title and description, the CPU model and the command, but no source code. Don't post or upload a report unless the user asks.

## If it fails

| Message | What to do |
|---|---|
| `outputs differ` | Run each program on a small input and compare. Usually formatting, sort order or a trailing newline. Fix the program; never drop the check. |
| `did not compile` | Read the compiler output shown. For Blood, `blood guide` lists the language rules. |
| `second limit` | Use a smaller input, or raise `--timeout`. |
| `over the memory limit` | Use a smaller input, or raise `--memory` and mention it. |
| `did not compile for WebAssembly` | Not fatal. The native results still stand. |

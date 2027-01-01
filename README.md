<div align="center">

<img src="logo.svg" width="170" alt="bloodyorange logo: a cut blood orange that doubles as a speedometer">

# bloodyorange

**Most Blood benchmarks run someone else's code. This one runs yours.**

Blood vs Rust, Python and Node.js · same CPU · same input · same answer, or no result

`pip install bloodyorange`

<img src="assets/cli.gif" width="860" alt="Terminal recording: bloodyorange compiles a search engine in four languages, shows live rounds, then prints times, memory and sizes">

<sub>A real run on a laptop with Blood 0.0.28, sped up about 9 times. When it's a tie, it says so.</sub>

</div>

> [!WARNING]
> **bloodyorange is an experimental tool for an early pre-alpha language.** Blood's own README says it "will change a lot, with no backward compatibility before 1.0", and new versions often come out within a day or two of each other. Expect results to change between versions, and programs or this tool to break. Use a result to learn something, not as the only reason for a production decision. See [Blood keeps changing](#blood-keeps-changing).

Published benchmarks tell you how someone else's program did on someone else's server. bloodyorange answers the question you actually have: did porting *this* to Blood pay off, on *my* machine?

Give it a Blood program, the Rust, Python or Node.js version it replaces, and an input file. bloodyorange compiles and races them in a locked-down container, checks that they print exactly the same thing, and hands you a receipt you can share.

## The report

Every race writes a page you can open, send to a teammate or post. It says what was raced, in which languages, and by how much. The dials are the logo: straight up is a tie, right means Blood was faster.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/report-dark.png">
  <img src="assets/report-light.png" alt="HTML report: speed dials for Rust, Node.js and Python, with charts for time, memory, binary size and WebAssembly size">
</picture>

It's one file with no external scripts or fonts, and it never includes your source code. You also get a Markdown version for pull requests and a JSON file with every sample.

## Try it

You need [Docker](https://docs.docker.com/get-docker/) and Python 3.9 or newer. It runs on Windows, macOS and Linux, on Intel, AMD and Arm chips, including Apple silicon Macs.

```sh
pip install bloodyorange
bloodyorange
```

If your system blocks `pip install` outside a virtual environment, as Homebrew, Debian and Ubuntu do, use `pipx install bloodyorange`.

No `pipx`? `python -m pip install bloodyorange` works too. To try it without installing, clone this repository and run `python bloodyorange.py`.

It asks which folder your programs are in, shows what it found, and starts the race. Press Enter to use the built-in examples. The first run downloads the compilers and builds a 3 GB Docker image, which takes several minutes. `bloodyorange clean` removes it again.

## Built-in examples

Median times from one laptop on 1 January 2027, one CPU, 12 rounds each, with Blood 0.0.30, Rust 1.101, Node.js 26 and Python 3.14. They will change as Blood does:

| Example | What it does | Blood | Rust | Node.js | Python |
|---|---|--:|--:|--:|--:|
| `search` | Index 20,000 documents and rank them for 200 queries (BM25); Blood and Rust too close to call | 155 ms | 188 ms | 1,826 ms | 3,331 ms |
| `routes` | Fastest routes across a city road map (Dijkstra) | 65.9 ms | **54.3 ms** | 421 ms | 921 ms |
| `latency` | p50, p95 and p99 response times per API endpoint | 189 ms | **130 ms** | 756 ms | 856 ms |
| `jsonfilter` | Decode JSON lines, keep slow errors | **59.6 ms** | 160 ms | 488 ms | 1,848 ms |
| `logregex` | Find failed API calls in a web log with a regex | **62.6 ms** | 83.2 ms | 209 ms | 516 ms |
| `wordcount` | Count words, sort by frequency | 389 ms | **327 ms** | 1,385 ms | 1,554 ms |

Against Rust, Blood won two, lost three, and one was too close to call. This was an ordinary laptop with other programs open, so expect your numbers to differ.

Run one with `bloodyorange demo search`, or all six with `bloodyorange demo`. To add one, make a folder in `examples/` with the programs, an `input.txt` and an `about.txt`.

## Compare your own code

Put the programs and an input file in any folder:

```text
myport/
  port.blood      required
  original.rs    at least one of .rs, .py or .js
  original.py
  input.txt      what every program reads
  about.txt      what to call it on the report
```

`about.txt` is two lines, so people reading your report know what was raced:

```text
title: Invoice sorter
description: Sorting algorithm (merge sort): sorts 1 million invoices by date
```

If you don't have one, the guided mode asks for both and saves the file for you.

Then point bloodyorange at it, or list files from anywhere:

```sh
bloodyorange run path/to/myport --open
bloodyorange run port.blood original.rs --input sample.txt --open
bloodyorange demo --open
```

Each program reads the input on stdin and writes its answer to stdout.

| Option | Default | |
|---|---|---|
| `--runs N` | 12 | timed rounds |
| `--warmup N` | 2 | untimed rounds first |
| `--memory SIZE` | `512m` | memory cap while timing |
| `--cpu N` | 2 | the CPU every program is pinned to (the last one on machines with fewer than 3) |
| `--timeout N` | 60 | seconds allowed per run |
| `--title TEXT` | from `about.txt` | name on the report |
| `--about TEXT` | from `about.txt` | one line on what the program does |
| `--no-wasm` | off | skip the WebAssembly size check |
| `--open` | off | open the report in your browser |

Each run writes three files to `results/` in the folder you run it from:

- `report.html`: what was raced and in which languages, a speed dial for each comparison, charts and full details, with no external scripts or fonts
- `receipt.md`: a table to paste into a pull request or post
- `receipt.json`: every sample, for your own analysis

Programs are single files. Rust can use `regex`, `serde` and `serde_json`; Blood can use `std` and the `regex` package; Python and Node.js get their standard libraries.

## Use it with a coding agent

[`skills/bloodyorange/SKILL.md`](skills/bloodyorange/SKILL.md) teaches an agent to set up a fair race, run it and report the result honestly. Copy that folder to where your agent looks for skills (for Claude Code, `.claude/skills/`), then ask: "Did my Blood port of `parser.py` pay off?"

## WebAssembly size

Each race also builds the Blood and Rust programs as WebAssembly, tuned for size, and reports the raw and gzipped files. Each file is run once to check it gives the same answer. WebAssembly speed isn't measured yet. Skip this step with `--no-wasm`.

Gzipped sizes for the built-in examples:

| Example | Blood | Rust |
|---|--:|--:|
| `search` | **26.2 KiB** | 38.3 KiB |
| `routes` | **18.0 KiB** | 26.6 KiB |
| `latency` | **33.2 KiB** | 34.0 KiB |
| `jsonfilter` | **23.9 KiB** | 38.1 KiB |
| `logregex` | **161 KiB** | 287 KiB |
| `wordcount` | **23.0 KiB** | 29.9 KiB |

## How it works

Everything runs locally: no account, no telemetry, no uploads. Your programs are compiled and raced in isolated, throwaway containers with no network, a read-only system, and only a copy of the files you chose.

Setup downloads the compilers once, pinned by checksum where the publisher provides one. Docker isolation is strong but not absolute, so treat code from strangers with the usual care.

## Blood keeps changing

Blood is [early pre-alpha](https://github.com/anomalyco/blood#readme) and makes no promise of backward compatibility before 1.0. Three releases came out between 30 December 2026 and 1 January 2027 alone. For this tool, that means:

- **The Blood version is pinned**, currently to 0.0.30. bloodyorange doesn't pick up a new Blood release by itself, so it may be behind the latest one.
- **A result belongs to one version.** Every receipt records the exact compiler versions. A newer Blood can be faster, slower or give a different winner, so don't compare receipts made with different versions as if they were the same test.
- **Your program may stop compiling** after bloodyorange moves to a newer Blood. Blood's release notes list the breaking changes.
- **bloodyorange is experimental too.** Its commands, options and receipt format may change before 1.0. It comes with no warranty; see the [licence](LICENSE).

## Fair by design

- **Same machine, same limits.** All programs run in one container, on the same single CPU, with the same memory cap and input.
- **Same answer first.** Output is hashed on every run. If one byte differs, you get an error and no speed numbers.
- **Taking turns.** Programs run in rotating order, and each comparison uses runs from the same round, so a busy moment affects everyone.
- **Honest ties.** If the middle 80% of rounds includes both a win and a loss, the verdict is "too close to call".
- **Same CPU features.** Rust and Blood are always built for the same CPU target: `x86-64-v3` on Intel and AMD, `generic` on Arm.

Keep these in mind when reading a result:

- The examples are plain, readable code, not tuned for speed. In the JSON example, for instance, Rust could go faster by borrowing strings instead of copying them. Expect tuned versions to rank differently.
- Times include start-up, which matters a lot for Python and Node.js on short jobs.
- With one CPU, multi-threaded programs get no benefit.
- Blood checks integer overflow in release builds and Rust doesn't by default. Rust's default `HashMap` resists hash-flooding attacks and Blood's `Map` doesn't.
- On Windows and macOS, Docker runs Linux in a virtual machine. Compare programs within one receipt, not across machines.

## What's next

- **Rattle**, as a fast follower. It has no prebuilt release yet, and building its compiler needs 32 GiB of memory and several hours.
- WebAssembly speed
- A GitHub Action that posts receipts on pull requests

## Related tools

bloodyorange isn't the only way to compare Blood with other languages. Depending on what you need, one of these may suit you better:

- [blood-benchmarks](https://github.com/anomalyco/blood-benchmarks): the Blood team's own benchmarks against Rust, C, C++, Go and Zig, using a fixed set of programs.
- [paint2blood](https://github.com/haalp/paint2blood) and [blood-anything](https://github.com/nazeeh111/blood-anything): translate existing code to Blood, check it against the original and time both.
- [fast-anything-blood](https://github.com/ChargingTrex/fast-anything-blood): times any two commands in alternating order and checks that their output matches.

bloodyorange doesn't translate code. It's for when you already have both versions and want to race up to four languages at once in one offline container, with memory, binary size and WebAssembly size in a report you can share.

## Development

```sh
python -m unittest discover tests    # needs Docker
python bloodyorange.py demo search   # runs this copy, not the installed one
python bloodyorange.py image         # rebuild after changing docker/
```

| File | |
|---|---|
| `bloodyorange.py` | runs the tool without installing it |
| `bloodyorange/cli.py` | command line, sandbox settings, statistics |
| `bloodyorange/ui.py`, `report.py` | terminal output; HTML, Markdown and JSON receipts |
| `logo.svg`, `bloodyorange/logo.py` | the logo, and its terminal version |
| `docker/` | the image, the in-container runner and the C timer |
| `skills/` | instructions for coding agents |
| `examples/` | six programs, each in four languages |

bloodyorange is an independent project, not affiliated with the Blood team.

## Contributing

Ideas, bug reports and results from other machines are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)

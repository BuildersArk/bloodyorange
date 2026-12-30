<div align="center">

<img src="logo.svg" width="170" alt="bloodyorange logo: a cut blood orange that doubles as a speedometer">

# bloodyorange

**Everyone has a Blood benchmark. This one runs your code.**

Blood vs Rust, Python and Node.js · same CPU · same input · same answer, or no result

<img src="assets/cli.gif" width="860" alt="Terminal recording: bloodyorange compiles a search engine in four languages, shows live rounds, then prints times, memory and sizes">

<sub>A real run on a laptop, sped up about 9 times. When it's a tie, it says so.</sub>

</div>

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
pipx install bloodyorange
bloodyorange
```

No `pipx`? `python -m pip install bloodyorange` works too. To try it without installing, clone this repository and run `python bloodyorange.py`.

It asks which folder your programs are in, shows what it found, and starts the race. Press Enter to use the built-in examples. The first run downloads the compilers and builds a 3 GB Docker image, which takes several minutes. `bloodyorange clean` removes it again.

## Built-in examples

Median times from the same laptop, one CPU, 12 rounds each:

| Example | What it does | Blood | Rust | Node.js | Python |
|---|---|--:|--:|--:|--:|
| `search` | Index 20,000 documents and rank them for 200 queries (BM25); often too close to call against Rust | 175 ms | 185 ms | 2,037 ms | 3,212 ms |
| `routes` | Fastest routes across a city road map (Dijkstra) | 64.6 ms | **53.6 ms** | 533 ms | 926 ms |
| `latency` | p50, p95 and p99 response times per API endpoint | 234 ms | **148 ms** | 924 ms | 1,020 ms |
| `jsonfilter` | Decode JSON lines, keep slow errors | **51.3 ms** | 139 ms | 470 ms | 1,450 ms |
| `logregex` | Find failed API calls in a web log with a regex | **69.4 ms** | 82.1 ms | 290 ms | 604 ms |
| `wordcount` | Count words, sort by frequency (Blood and Rust too close to call) | 458 ms | 416 ms | 1,439 ms | 1,755 ms |

Blood won two, Rust won two, and two are near ties.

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
| `search` | **29.3 KiB** | 38.1 KiB |
| `routes` | **19.7 KiB** | 26.7 KiB |
| `latency` | 35.1 KiB | **34.0 KiB** |
| `jsonfilter` | **22.5 KiB** | 38.2 KiB |
| `logregex` | **162 KiB** | 294 KiB |
| `wordcount` | **24.6 KiB** | 30.1 KiB |

## How it works

Everything runs locally: no account, no telemetry, no uploads. Your programs are compiled and raced in isolated, throwaway containers with no network, a read-only system, and only a copy of the files you chose.

Setup downloads the compilers once, pinned by checksum where the publisher provides one. Docker isolation is strong but not absolute, so treat code from strangers with the usual care.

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

Blood is pre-alpha and changes often, so its version is pinned (currently 0.0.28).

bloodyorange is an independent project, not affiliated with the Blood team.

## Contributing

Ideas, bug reports and results from other machines are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)

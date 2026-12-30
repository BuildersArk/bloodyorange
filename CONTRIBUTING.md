# Contributing

Thanks for helping. Small, focused pull requests are easiest to review. For anything large, open an issue first.

## Good first contributions

- **A new example.** Add a folder to `examples/` with the same program as `main.blood`, `main.rs`, `main.js` and `main.py`, plus `input.txt` (keep it under 1 MB) and `about.txt`.
- **Results from your machine.** Open an issue with your `receipt.md`, especially if they disagree with ours.
- **A fairer comparison.** If an example handicaps any language, tell us or fix it. That includes making Rust faster.

## Rules for examples

- Same algorithm and same output in every language.
- Plain, readable code, not tuned for one side.
- Only the libraries listed in the README.

## Running the tests

```sh
python -m unittest discover tests
```

You need Docker. The first run builds the image, which takes several minutes. The tool itself uses only the Python standard library; please keep it that way.

After changing anything in `docker/`, raise the number at the end of `IMAGE` in `bloodyorange/cli.py` so everyone gets the new image.

## Licence

There is no CLA to sign. By contributing, you agree that your work is released under this project's [MIT licence](LICENSE) and that you have the right to contribute it.

Please also follow the [code of conduct](CODE_OF_CONDUCT.md).

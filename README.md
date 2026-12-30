# `rules_neanes`

[Bazel](https://bazel.build) rules that print scores in Byzantine notation, made with
[Neanes](https://github.com/neanes/neanes), as PDFs. They work on Linux and on a Mac.

- **Nothing to install.** Bazel downloads a fixed version of Neanes, now 0.5.61.
- **Only what changed is printed again.**
- **A score that can't be printed fails the build,** and is named in the log.
- **Fonts can be part of the build,** so that every computer prints the same and a changed font
  prints the scores again.

## Use

It isn't in the [Bazel Central Registry](https://registry.bazel.build) yet. Put this in
`MODULE.bazel`, with the commit that you want:

```python
bazel_dep(name = "rules_neanes", version = "0.1.0")
git_override(
    module_name = "rules_neanes",
    commit = "...",
    remote = "https://github.com/phaedon/rules_neanes.git",
)
```

And in `BUILD.bazel`:

```python
load("@rules_neanes//neanes:defs.bzl", "neanes_pdf")

neanes_pdf(
    name = "pdfs",
    srcs = glob(["**/*.byzx"]),
    batches = 24,
    fonts = ["fonts/GFSSolomos.otf"],
)
```

`bazel build :pdfs` makes `a/x.pdf` of `a/x.byzx`, in `bazel-bin/`.

| Attribute | |
| --- | --- |
| `srcs` | the scores |
| `fonts` | fonts that the scores use and that don't come with Neanes: `.otf` or `.ttf` files. Leave it out to use installed ones. Bazel doesn't notice when those change, and Neanes takes another font without a warning if one is missing |
| `batches` | how many times to start Neanes, 1 by default. Starting it takes most of the time, but when a score changes, its whole batch is printed again. About 20 scores in each works well |

## Good to know

- **Linux** needs Xvfb, for a screen that nobody sees: `sudo apt-get install xvfb`. GitHub's Ubuntu
  runners have it.
- **On a Mac,** Neanes opens for a moment while it prints. The `fonts` are lent to all programs
  until it is done, so batches with `fonts` are printed one at a time.
- Neanes runs outside Bazel's sandbox, because it needs the screen.

## Releases

Change `version` in `MODULE.bazel`, and push a tag with the same version, such as `v0.1.1`. A
workflow then makes a release with a source archive, and with the `source.json` that the Bazel
Central Registry needs for it.

## License

[MIT](LICENSE). Neanes itself is downloaded, not included, and has the GPL.

`examples/fonts` has GFS Solomos, by the Greek Font Society, under the
[Open Font License](examples/fonts/OFL.txt).

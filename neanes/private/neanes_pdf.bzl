"""The neanes_pdf rule."""

def _neanes_pdf_impl(ctx):
    if ctx.attr.batches < 1:
        fail("batches must be at least 1", attr = "batches")

    # By a hash of the name, so that a new score changes only one batch.
    batches = {}
    for src in ctx.files.srcs:
        batches.setdefault(hash(src.short_path) % ctx.attr.batches, []).append(src)

    pdfs = []
    folder = ctx.label.package + "/" if ctx.label.package else ""
    for srcs in batches.values():
        args = ctx.actions.args()
        args.add("--neanes", ctx.file._neanes)
        args.add_all(ctx.files.fonts, before_each = "--font")
        outputs = []
        for src in srcs:
            if src.short_path.startswith(folder):
                name = src.short_path.removeprefix(folder)
            else:
                name = src.basename
            pdf = ctx.actions.declare_file(name.removesuffix(".byzx") + ".pdf")
            outputs.append(pdf)
            args.add("--score")
            args.add(src)
            args.add(pdf)
        ctx.actions.run(
            outputs = outputs,
            inputs = srcs + ctx.files.fonts + [ctx.file._neanes],
            executable = ctx.executable._print,
            arguments = [args],
            mnemonic = "NeanesPdf",
            progress_message = "Printing {} with Neanes".format(
                srcs[0].short_path if len(srcs) == 1 else "{} scores, such as {},".format(len(srcs), srcs[0].short_path),
            ),
            # Neanes is a program with windows, so it needs the screen and can't be in a sandbox.
            execution_requirements = {"no-sandbox": "1", "no-remote-exec": "1"},
        )
        pdfs.extend(outputs)
    return [DefaultInfo(files = depset(pdfs))]

neanes_pdf = rule(
    implementation = _neanes_pdf_impl,
    doc = "Prints scores made with Neanes: a/x.byzx becomes a/x.pdf.",
    attrs = {
        "srcs": attr.label_list(
            doc = "The scores.",
            allow_files = [".byzx"],
            mandatory = True,
        ),
        "fonts": attr.label_list(
            doc = "Fonts that the scores use and that don't come with Neanes. They don't have to be installed.",
            allow_files = [".otf", ".ttf"],
        ),
        "batches": attr.int(
            doc = "How many times to start Neanes for the scores. Starting it takes most of the time, " +
                  "but when a score changes, its whole batch is printed again.",
            default = 1,
        ),
        "_neanes": attr.label(default = "@neanes//:neanes.txt", allow_single_file = True),
        "_print": attr.label(default = "//neanes/private:print", executable = True, cfg = "exec"),
    },
)

"""A repository with Neanes for this computer."""

NEANES_VERSION = "0.5.61"

# The system and processor, the end of the file's name, and its SHA-256.
_DOWNLOADS = {
    "linux_x86_64": (".AppImage", "e4d3009c386686e9294f44cd783c16ccce7154b00e6888bf3495daf230cadc80"),
    "linux_arm64": ("-arm64.AppImage", "0ec658c5c21effa8bf73b185cf7423e7a87b3c599abebeba007785119582307f"),
    "mac_x86_64": ("-mac.zip", "aeaf7311c32a958101bc74ff09da6b587f54ae8336ac32f51e49c91a2a297842"),
    "mac_arm64": ("-arm64-mac.zip", "c41f3b22b2951e09525df7a29b3dc131788bbe37d78fbf321cf1ed483e716737"),
}

def _platform(os):
    system = "mac" if os.name.startswith("mac") else os.name
    processor = {"aarch64": "arm64", "amd64": "x86_64"}.get(os.arch, os.arch)
    return system + "_" + processor

def _neanes_repository_impl(ctx):
    platform = _platform(ctx.os)
    if platform not in _DOWNLOADS:
        fail("There is no Neanes for {}, only for {}".format(platform, ", ".join(_DOWNLOADS)))
    ending, sha256 = _DOWNLOADS[platform]
    archive = "download" + ending
    ctx.download(
        url = "https://github.com/neanes/neanes/releases/download/v{v}/Neanes-{v}{ending}".format(
            v = NEANES_VERSION,
            ending = ending,
        ),
        output = archive,
        sha256 = sha256,
        executable = True,
    )

    # ditto keeps the links inside a Mac app, which Bazel's own extract doesn't.
    if platform.startswith("mac"):
        unpack = ["ditto", "-x", "-k", archive, "."]
        program = "Neanes.app/Contents/MacOS/Neanes"
    else:
        unpack = [ctx.path(archive), "--appimage-extract"]
        program = "squashfs-root/neanes"
    result = ctx.execute(unpack)
    if result.return_code or not ctx.path(program).exists:
        fail("Can't unpack Neanes: " + result.stdout + result.stderr)
    ctx.delete(archive)

    # Actions depend on this small file instead of the thousands in the app. It names the
    # program, and the checksum makes it change with every version.
    ctx.file("neanes.txt", "{}\n{}\n".format(program, sha256))
    ctx.file("BUILD.bazel", 'exports_files(["neanes.txt"], visibility = ["//visibility:public"])\n')

neanes_repository = repository_rule(implementation = _neanes_repository_impl)

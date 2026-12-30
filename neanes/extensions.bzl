"""Downloads Neanes."""

load("//neanes/private:repository.bzl", "neanes_repository")

def _neanes_impl(_ctx):
    neanes_repository(name = "neanes")

neanes = module_extension(implementation = _neanes_impl)

"""The Windows bundle's own entry (ADR-0010 decision 4, Amendment A-1). python.org's package for embedding runs the
folder this file is in - `python\\python.exe app ARGUMENTS` - and finds the code beside it: raqib2's agent-side code
and the engine's package. `app engine ARGUMENTS` runs the engine's own command line (the service's child, P2.2);
any other is raqib2's. Nothing here reads the environment or writes a file."""

import sys


def main(argv):
    if argv[:1] == ["engine"]:
        from raqib import cli as engine_cli
        return engine_cli.main(argv[1:])
    from raqib2 import cli
    return cli.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

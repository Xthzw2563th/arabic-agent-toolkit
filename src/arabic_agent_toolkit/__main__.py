"""Allow ``python -m arabic_agent_toolkit`` to run the CLI."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())

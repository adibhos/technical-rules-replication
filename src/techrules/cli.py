"""``techrules``: the core command line (data pipeline, backtest, risk) with the VMA rule strategy."""

from __future__ import annotations

import sys

from quantcore import cli as core_cli

from .strategy import RulesConfig, RuleStrategy


def main(argv: list[str] | None = None) -> int:
    return core_cli.main(argv, prog="techrules", factory=RuleStrategy, config_cls=RulesConfig,
                         label="BLL moving-average rule, long / cash")


if __name__ == "__main__":
    sys.exit(main())

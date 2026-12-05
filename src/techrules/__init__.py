"""Replication of Brock, Lakonishok and LeBaron (1992): simple technical trading rules on a daily index.

    rules          VMA / FMA / TRB rule family and positions (no look-ahead)
    stats          buy-day / sell-day statistics and t-tests in BLL's table layout
    nulls          bootstrap null models: random walk, AR(1), GARCH(1,1)-M
    reality_check  White's Reality Check and Hansen's SPA across the rule family (STW 1999)
    data           ^GSPC through quantcore's index path, with the documented repairs
    strategy       a rule traded long / cash through the quantcore engine
"""

__version__ = "0.1.0"

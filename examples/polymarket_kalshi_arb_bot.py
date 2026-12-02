"""Polymarket vs Kalshi Cross-Venue Arbitrage Scanner (Freedom Engine Starter Kit).

Runs in free pre-flight dry-run mode (0 Sats) by default. Set FREEDOM_M2M_PASS
to execute live scans (10 Sats / ~$0.0094 USDC per call).
"""

import json
import os
from freedom_sdk import FreedomM2MClient


def main() -> None:
    m2m_pass = os.getenv("FREEDOM_M2M_PASS")
    dry_run = not bool(m2m_pass)
    client = FreedomM2MClient(m2m_pass=m2m_pass)

    res = client.prediction_arb(
        query="fed rate",
        min_spread_pct=1.5,
        limit=10,
        dryRun=dry_run,
    )
    print(json.dumps(res, indent=2))
    if dry_run:
        print("\n[DryRun] Set FREEDOM_M2M_PASS=m2m-pass-... (https://m2mfreedom.com/#buy-pass) for live arbitrage quotes.")


if __name__ == "__main__":
    main()

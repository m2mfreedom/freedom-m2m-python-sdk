"""Base Pre-Trade Honeypot & Rug Pull Safety Guard (Freedom Engine Starter Kit).

Screens any Base, Ethereum, Arbitrum, or Solana token before executing a swap.
Defaults to ?dryRun=true (0 Sats) unless FREEDOM_M2M_PASS is set (5 Sats / $0.005).
"""

import json
import os
from freedom_sdk import FreedomM2MClient


def main() -> None:
    m2m_pass = os.getenv("FREEDOM_M2M_PASS")
    dry_run = not bool(m2m_pass)
    client = FreedomM2MClient(m2m_pass=m2m_pass)

    # Example: Base Mainnet USDC contract
    token = os.getenv("TARGET_TOKEN", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913")
    report = client.honeypot_guard(address=token, chain="base", dryRun=dry_run)
    print(json.dumps(report, indent=2))

    if not dry_run:
        safe = not report.get("data", {}).get("isHoneypot", False)
        print(f"\nPre-trade verdict: {'SAFE TO ROUTE' if safe else 'BLOCKED BY HONEYPOT GUARD'}")


if __name__ == "__main__":
    main()

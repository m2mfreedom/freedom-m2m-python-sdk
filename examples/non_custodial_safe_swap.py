"""Non-Custodial Safe Swap Builder (Freedom Engine Wave 4 — 5 Sats + 0.45% fee).

Returns AML/OFAC/honeypot-screened unsigned calldata and exact-amount ERC-20
approval data (zero MAX_UINT256). Private keys never leave your machine.
"""

import json
import os
import urllib.request
from freedom_sdk import FreedomM2MClient


def preview_fee_savings(amount_usd: float = 1000.0) -> dict:
    url = f"https://m2mfreedom.com/api/v1/free/swap-fee-calculator?amountUsd={amount_usd}&type=swap"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("=== Free Swap Savings Calculator (0 Sats) ===")
    print(json.dumps(preview_fee_savings(1000.0), indent=2))

    m2m_pass = os.getenv("FREEDOM_M2M_PASS")
    dry_run = not bool(m2m_pass)
    user_wallet = os.getenv("USER_EVM_ADDRESS", "0x50A9f6256F1d9c20E5Bc76FED6eEdB65C1219D34")

    client = FreedomM2MClient(m2m_pass=m2m_pass)
    quote = client.swap_build(
        sell_token="USDC",
        buy_token="ETH",
        amount=25,
        user_address=user_wallet,
        chain="base",
        slippage_bps=50,
        dryRun=dry_run,
    )
    print("\n=== Safe Swap Builder Output ===")
    print(json.dumps(quote, indent=2))


if __name__ == "__main__":
    main()

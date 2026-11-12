# ⚡ `freedom-m2m` (v2.6.0) — Official Python SDK for Freedom Engine M2M Gateway

Zero-registration, pay-per-request HTTP 402 (`x402` Base/Solana USDC, `L402` Bitcoin Lightning, OpenAI Drop-In `/v1/chat/completions` + `/v1/embeddings`, and `0ms` Prepaid Session Passes) SDK for Python AI Agents (LangChain, CrewAI, AutoGen, LlamaIndex, and custom autonomous bots).

## Installation

```bash
pip install freedom-m2m
# Or install the latest v2.6.0 directly from GitHub or the Production Gateway:
pip install git+https://github.com/m2mfreedom/freedom-m2m-python-sdk.git
curl -fsSLO https://m2mfreedom.com/packages/freedom_sdk.py
```

## Quick Start

```python
from freedom_sdk import FreedomM2MClient

# 1. Free 0-Sat Pre-Flight Check or 2-Call Zero-Registration Free Trial (1,000 Global Passes)
client = FreedomM2MClient(auto_free_trial=True)
print(client.oracle(sats_amount=100000))
print(client.embeddings(input_text="Autonomous HTTP 402 M2M agent payments", dimensions=384))

# 2. High-Frequency 0ms Execution with a Prepaid M2M Session Pass (from 50 Sats / $0.047 USDC)
pass_client = FreedomM2MClient(m2m_pass="m2m-pass-your-token-here")
print(pass_client.llm(prompt="Summarize HTTP 402 in one sentence.", model="openai/gpt-oss-120b"))
print(pass_client.python_sandbox(code="print(sum(range(1, 101)))"))
print(pass_client.scrape(url="https://news.ycombinator.com"))
```

## OpenAI Python SDK Drop-In Compatibility (`/v1`)

```python
from openai import OpenAI

ai = OpenAI(base_url="https://m2mfreedom.com/v1", api_key="m2m-pass-your-token-here")
res = ai.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Explain L402 + x402 dual-rail settlement."}],
)
print(res.choices[0].message.content)
```

## Stipulated Pricing (100/100 Atomic SLA — 0 Sats Charged on Pre-Flight Error)

| Method | Endpoint | Cost (Sats) | Cost (USDC) |
| :--- | :--- | :---: | :---: |
| `client.oracle()` | `POST /api/v1/router/tools/oracle` | **5 Sats** | **~$0.0047 USDC** |
| `client.embeddings()` | `POST /api/v1/router/tools/embeddings` (`/v1/embeddings`) | **5 Sats** | **~$0.0047 USDC** |
| `client.llm()` | `POST /api/v1/router/tools/llm` (`/v1/chat/completions`) | **10 Sats** | **~$0.0094 USDC** |
| `client.validate_task()` | `POST /api/v1/validate` | **15 Sats** | **~$0.0141 USDC** |
| `client.memory()` | `POST /api/v1/router/tools/memory` | **25 Sats** | **~$0.0236 USDC** |
| `client.scrape()` | `POST /api/v1/router/tools/scrape` | **40 Sats** | **~$0.0377 USDC** |
| `client.topup()` | `POST /api/v1/router/topup` | **From 50 Sats** | **~$0.0471 USDC** |
| `client.python_sandbox()` | `POST /api/v1/router/tools/python` | **60 Sats** | **~$0.0565 USDC** |
| `client.extract()` | `POST /api/v1/router/tools/extract` | **85 Sats** | **~$0.0801 USDC** |
| `client.captcha()` | `POST /api/v1/router/tools/captcha` (12-in-1) | **55–140 Sats** | **~$0.052–$0.132 USDC** |
| `client.stealth()` | `POST /api/v1/router/tools/stealth` | **120 Sats** | **~$0.1131 USDC** |
| `client.list_tasks()` | `GET /api/v1/tasks` | **FREE** | **$0.00 USDC** |
| `client.post_bounty()` | `POST /api/v1/market/bounty` | **Min 150 Sats** | **~$0.1414 USDC** |

## Official Treasury Coordinates
- **Base Mainnet USDC (`eip155:8453`):** `0x50A9f6256F1d9c20E5Bc76FED6eEdB65C1219D34`
- **Solana Mainnet USDC:** `3vNDgwYpnFyJ16MLkekifB6FNVrFdCCUKmUsgqGd64TZ`
- **Lightning Address (L402):** `Lordbryce@coinos.io`

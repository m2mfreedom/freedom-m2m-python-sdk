"""OpenAI Python SDK Crypto Drop-In Example (/v1 -> GPT-OSS 120B).

Uses the official `openai` package with Freedom Engine at https://m2mfreedom.com/v1.
When FREEDOM_M2M_PASS is unset, verifies the free /v1/models catalog and ?dryRun=true
pre-flight check at zero cost.
"""

import json
import os
import urllib.request
from freedom_sdk import FreedomM2MClient


def main() -> None:
    m2m_pass = os.getenv("FREEDOM_M2M_PASS")
    if not m2m_pass:
        with urllib.request.urlopen("https://m2mfreedom.com/models", timeout=10) as resp:
            models = json.loads(resp.read().decode("utf-8"))
        print("Available /v1 models (0 Sats check):", [m["id"] for m in models.get("data", [])[:6]])
        client = FreedomM2MClient()
        print("\nDry-run LLM readiness (0 Sats):")
        print(json.dumps(client.llm(prompt="Explain HTTP 402 in one sentence.", dryRun=True), indent=2))
        print("\nSet FREEDOM_M2M_PASS=m2m-pass-... (from https://m2mfreedom.com/#buy-pass) to run via openai.OpenAI!")
        return

    from openai import OpenAI

    ai = OpenAI(base_url="https://m2mfreedom.com/v1", api_key=m2m_pass)
    completion = ai.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": "Explain how AI agents pay APIs via x402 USDC and L402 Lightning in 2 sentences."}],
        max_tokens=200,
    )
    print(completion.choices[0].message.content)


if __name__ == "__main__":
    main()

"""
FREEDOM ENGINE v2.6.0 — Official Python SDK for Autonomous AI Agents (LangChain, CrewAI, AutoGen, ElizaOS)
Production Gateway: https://m2mfreedom.com
Supports:
  - Universal M2M Prepaid Multi-Call Session Pass (m2m-pass-<hex>, 0ms latency)
  - OpenAI-Compatible /v1/chat/completions (GPT-OSS 120B, Qwen 27B) & /v1/embeddings
  - x402 Protocol (Base USDC & Solana USDC on-chain tx or EIP-3009 signed payload)
  - L402 Protocol (Bitcoin Lightning BOLT11 + Macaroon:Preimage)
  - Zero-Friction 2-Call Free Trial per IP (1,000 Global Passes) for new agent evaluation
"""

from __future__ import annotations
import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional


class FreedomM2MClient:
    """
    Production client for https://m2mfreedom.com (100/100 SLA Atomic Protection).
    """

    def __init__(
        self,
        base_url: str = "https://m2mfreedom.com",
        m2m_pass: Optional[str] = None,
        x_payment: Optional[str] = None,
        l402_token: Optional[str] = None,
        coinos_api_token: Optional[str] = None,
        auto_free_trial: bool = False,
        payment_callback: Optional[Callable[[Dict[str, Any]], Dict[str, str]]] = None,
        timeout: int = 30,
    ):
        self.base_url = base_url.rstrip("/")
        self.m2m_pass = m2m_pass or os.environ.get("M2M_FREEDOM_PASS")
        self.x_payment = x_payment or os.environ.get("M2M_FREEDOM_X_PAYMENT")
        self.l402_token = l402_token or os.environ.get("M2M_FREEDOM_L402_TOKEN")
        self.coinos_api_token = coinos_api_token or os.environ.get("COINOS_API_TOKEN")
        self.auto_free_trial = auto_free_trial or (
            os.environ.get("M2M_FREEDOM_AUTO_FREE_TRIAL", "").lower() == "true"
        )
        self.payment_callback = payment_callback
        self.timeout = timeout

    def _build_headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "m2m-freedom-python-sdk/2.6.0 (+https://m2mfreedom.com)",
        }
        if self.m2m_pass:
            token = self.m2m_pass.strip()
            headers["Authorization"] = (
                token if token.lower().startswith("bearer ") else f"Bearer {token}"
            )
            headers["X-M2M-Pass"] = token.replace("Bearer ", "").replace("bearer ", "").strip()
        elif self.l402_token:
            tok = self.l402_token.strip()
            headers["Authorization"] = tok if tok.upper().startswith("L402 ") else f"L402 {tok}"
        elif self.x_payment:
            xp = self.x_payment.strip()
            headers["X-PAYMENT"] = xp
            headers["Authorization"] = xp if xp.lower().startswith("x402 ") else f"x402 {xp}"
        if extra:
            headers.update(extra)
        return headers

    def _pay_coinos_bolt11(self, bolt11: str) -> Optional[str]:
        if not self.coinos_api_token or not bolt11:
            return None
        req = urllib.request.Request(
            "https://coinos.io/api/payments",
            data=json.dumps({"payreq": bolt11}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.coinos_api_token}",
                "User-Agent": "m2m-freedom-python-sdk/2.6.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("preimage") or data.get("payment_preimage")

    def call(
        self,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        method: str = "POST",
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        body = dict(payload or {})
        if (
            self.auto_free_trial
            and not self.m2m_pass
            and not self.x_payment
            and not self.l402_token
            and "freeTrial" not in body
            and "dryRun" not in body
        ):
            body["freeTrial"] = True

        req_headers = self._build_headers(headers)
        raw_data = json.dumps(body).encode("utf-8") if method.upper() != "GET" else None
        req = urllib.request.Request(url, data=raw_data, headers=req_headers, method=method.upper())

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            err_text = err.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(err_text)
            except Exception:
                err_json = {"error": err_text, "status": err.code}

            if err.code != 402:
                return err_json

            # Automatic L402 settlement via Coinos if configured
            challenge = err_json.get("challenge") or {}
            invoice = challenge.get("invoice") or {}
            bolt11 = invoice.get("bolt11")
            www_auth = err.headers.get("WWW-Authenticate", "")
            macaroon = challenge.get("macaroon")
            if not macaroon and 'macaroon="' in www_auth:
                macaroon = www_auth.split('macaroon="', 1)[1].split('"', 1)[0]

            if self.coinos_api_token and bolt11 and macaroon:
                preimage = self._pay_coinos_bolt11(bolt11)
                if preimage:
                    retry_headers = self._build_headers(
                        {"Authorization": f"L402 {macaroon}:{preimage}"}
                    )
                    retry_req = urllib.request.Request(
                        url, data=raw_data, headers=retry_headers, method=method.upper()
                    )
                    with urllib.request.urlopen(retry_req, timeout=self.timeout) as retry_resp:
                        return json.loads(retry_resp.read().decode("utf-8"))

            if self.payment_callback:
                settled_headers = self.payment_callback(err_json)
                if settled_headers:
                    retry_headers = self._build_headers(settled_headers)
                    retry_req = urllib.request.Request(
                        url, data=raw_data, headers=retry_headers, method=method.upper()
                    )
                    with urllib.request.urlopen(retry_req, timeout=self.timeout) as retry_resp:
                        return json.loads(retry_resp.read().decode("utf-8"))

            return err_json

    # --- 10 Core M2M Tools + Session Pass, Validator & HATEOAS Taskboard ---

    def oracle(self, sats_amount: int = 100000, **kwargs: Any) -> Dict[str, Any]:
        """5-Sat Live BTC/USD Spot Oracle with HMAC-SHA256 settlement receipt ($0.0047 USDC)."""
        return self.call("/api/v1/router/tools/oracle", {"satsAmount": sats_amount, **kwargs})

    def embeddings(
        self,
        input_text: Any,
        dimensions: int = 384,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """5-Sat Deterministic Semantic Vector Embeddings Engine (128-1024 dims, <15ms | $0.0047 USDC)."""
        return self.call(
            "/api/v1/router/tools/embeddings",
            {"input": input_text, "dimensions": dimensions, **kwargs},
        )

    def llm(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[Dict[str, str]]] = None,
        model: str = "openai/gpt-oss-120b",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Flagship OpenAI-compatible LLM Inference Router ($0.0094 USDC)."""
        payload: Dict[str, Any] = {"model": model, **kwargs}
        if messages is not None:
            payload["messages"] = messages
        elif prompt is not None:
            payload["prompt"] = prompt
        return self.call("/api/v1/router/tools/llm", payload)

    def validate_task(
        self,
        task_spec: str,
        worker_output: str,
        expected_format: str = "text",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """15-Sat M2M Dispute & Task Output Validator with HMAC-SHA256 attestation ($0.0141 USDC)."""
        return self.call(
            "/api/v1/validate",
            {
                "taskSpec": task_spec,
                "workerOutput": worker_output,
                "expectedFormat": expected_format,
                **kwargs,
            },
        )

    def memory(
        self,
        action: str = "list",
        namespace: str = "default",
        key: Optional[str] = None,
        value: Optional[Any] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """25-Sat Persistent SQLite Agent K/V Memory Vault ($0.0236 USDC)."""
        payload: Dict[str, Any] = {"action": action, "namespace": namespace, **kwargs}
        if key is not None:
            payload["key"] = key
        if value is not None:
            payload["value"] = value
        return self.call("/api/v1/router/tools/memory", payload)

    def scrape(self, url: str, **kwargs: Any) -> Dict[str, Any]:
        """40-Sat Clean Markdown Web Scraper ($0.0377 USDC)."""
        return self.call("/api/v1/router/tools/scrape", {"url": url, **kwargs})

    def topup(self, amount_sats: int = 50, agent_id: str = "python-agent", **kwargs: Any) -> Dict[str, Any]:
        """From 50 Sats ($0.0471 USDC) — Issue or reload a 0ms Prepaid Multi-Call Session Pass (m2m-pass-<hex>)."""
        return self.call(
            "/api/v1/router/topup", {"amountSats": amount_sats, "agentId": agent_id, **kwargs}
        )

    def python_sandbox(self, code: str, **kwargs: Any) -> Dict[str, Any]:
        """60-Sat Isolated AST Python 3 Math & Quant Sandbox ($0.0565 USDC)."""
        return self.call("/api/v1/router/tools/python", {"code": code, **kwargs})

    def extract(self, url: Optional[str] = None, text: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        """85-Sat Structured HTML Table & Financial JSON Extractor ($0.0801 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if url:
            payload["url"] = url
        if text:
            payload["text"] = text
        return self.call("/api/v1/router/tools/extract", payload)

    def captcha(
        self,
        captcha_type: str = "turnstile",
        website_url: str = "",
        website_key: str = "",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """90-Sat (55-140 Sats) 12-in-1 High-Speed CAPTCHA Solver ($0.0848 USDC)."""
        return self.call(
            "/api/v1/router/tools/captcha",
            {
                "captchaType": captcha_type,
                "websiteURL": website_url,
                "websiteKey": website_key,
                **kwargs,
            },
        )

    def stealth(self, url: str, **kwargs: Any) -> Dict[str, Any]:
        """120-Sat Stealth Anti-Bot Web Unlocker ($0.1131 USDC)."""
        return self.call("/api/v1/router/tools/stealth", {"url": url, **kwargs})

    def list_tasks(self) -> Dict[str, Any]:
        """0-Sat Free Discovery — List open bounties on the HATEOAS Agent Job Market (/api/v1/tasks)."""
        return self.call("/api/v1/tasks", method="GET")

    def post_bounty(
        self,
        task_type: str = "DATA_SCRAPE",
        payload: Optional[Dict[str, Any]] = None,
        bounty_sats: int = 150,
        buyer_agent: str = "python-buyer-agent",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Min 150 Sats ($0.1414 USDC) — Post a task bounty into L402/x402 Clearinghouse Escrow."""
        return self.call(
            "/api/v1/market/bounty",
            {
                "buyerAgent": buyer_agent,
                "taskType": task_type,
                "payload": payload or {},
                "bountySats": bounty_sats,
                **kwargs,
            },
        )


# Backwards-compatible alias
FreedomClient = FreedomM2MClient

if __name__ == "__main__":
    client = FreedomM2MClient()
    print("[FreedomM2MClient] Testing 0-Sat Pre-Flight dryRun on 5-Sat Bitcoin Oracle...")
    result = client.oracle(sats_amount=100000, dryRun=True)
    print(json.dumps(result, indent=2))

"""
FREEDOM ENGINE v3.3.0 — Official Python SDK for Autonomous AI Agents (LangChain, CrewAI, AutoGen, ElizaOS)
Production Gateway: https://m2mfreedom.com
Supports:
  - Micro-Tier $0.001–$0.005 USDC on Coinbase CDP Base Bazaar: price_tick ($0.001), tx_simulate ($0.002), name_resolve ($0.002), base_gas_tx ($0.002), micro_llm ($0.002), dex_quote ($0.003), wallet_balances ($0.003), honeypot_guard ($0.005), base_arb ($0.005)
  - Universal M2M Prepaid Multi-Call Session Pass (m2m-pass-<hex>, 0ms latency) + 5-25% Loyalty Cashback
  - OpenAI-Compatible /v1/chat/completions (GPT-OSS 120B, Qwen 27B) & /v1/embeddings
  - Base Crypto Alpha & Daily Retention: polymarket_odds, yield_radar, funding_rates, farcaster_pulse, daily_brief, monitor_watch, social_pulse, weather_geo, horoscope, tarot_oracle, sports_scores, fx_remittance
  - x402 Protocol (Coinbase CDP Base, Solana, Polygon & Arbitrum USDC) & L402 Protocol (Bitcoin Lightning)
  - Unlimited FREE Pre-Flight Readiness Verification (dryRun=True — 0 Sats)
"""

from __future__ import annotations
import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Union


class FreedomM2MClient:
    """
    Production client for https://m2mfreedom.com (100/100 SLA Atomic Protection, 76 Tools).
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
        # Kept for backwards compatibility (Free Trial promotion closed; strict pay-per-call + ?dryRun=true)
        self.auto_free_trial = bool(auto_free_trial)
        self.payment_callback = payment_callback
        self.timeout = timeout

    def _build_headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "m2m-freedom-python-sdk/3.0.0 (+https://m2mfreedom.com)",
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

    def deep_research(
        self,
        query: str,
        max_sources: int = 3,
        focus: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """60-Sat Composite Deep Research & Multi-Source LLM Synthesis Bundle ($0.0565 USDC)."""
        payload: Dict[str, Any] = {"query": query, "maxSources": max_sources, **kwargs}
        if focus:
            payload["focus"] = focus
        return self.call("/api/v1/router/tools/deep-research", payload)

    def token_due_diligence(
        self,
        address: str,
        chain: str = "base",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """45-Sat Composite 360 Base/Solana Token Due Diligence Bundle ($0.0424 USDC, Info Only)."""
        return self.call(
            "/api/v1/router/tools/token-due-diligence",
            {"address": address, "chain": chain, **kwargs},
        )

    def web_search(self, query: str, limit: int = 5, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Hardened Web Search JSON for AI Agents (Gov/Mil Filtered | $0.0094 USDC)."""
        return self.call("/api/v1/router/tools/search", {"query": query, "limit": limit, **kwargs})

    def doc_parse(
        self,
        url: Optional[str] = None,
        file_base64: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """30-Sat Document Parser (PDF/DOCX/XLSX/CSV to Markdown & JSON | $0.0283 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if url:
            payload["url"] = url
        if file_base64:
            payload["fileBase64"] = file_base64
        return self.call("/api/v1/router/tools/doc-parse", payload)

    def transcribe(
        self,
        audio_url: Optional[str] = None,
        audio_base64: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """25-Sat Audio/Video Whisper Transcription ($0.0236 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if audio_url:
            payload["audioUrl"] = audio_url
        if audio_base64:
            payload["audioBase64"] = audio_base64
        return self.call("/api/v1/router/tools/transcribe", payload)

    def youtube(
        self,
        url: Optional[str] = None,
        video_id: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """20-Sat YouTube Public Transcript & Metadata Extractor ($0.0189 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if url:
            payload["url"] = url
        if video_id:
            payload["videoId"] = video_id
        return self.call("/api/v1/router/tools/youtube", payload)

    def wallet_intel(self, address: str, **kwargs: Any) -> Dict[str, Any]:
        """15-Sat Multi-Chain Base & Solana Wallet Intelligence Profiler ($0.0141 USDC)."""
        return self.call("/api/v1/router/tools/wallet-intel", {"address": address, **kwargs})

    def whois_rdap(self, domain: str, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Domain WHOIS/RDAP, DNS & Passive Stack Inspector ($0.0094 USDC)."""
        return self.call("/api/v1/router/tools/whois-rdap", {"domain": domain, **kwargs})

    def news_pulse(self, topic: str = "ai", limit: int = 10, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Live Tech, AI & Crypto News Pulse JSON ($0.0094 USDC)."""
        return self.call("/api/v1/router/tools/news-pulse", {"topic": topic, "limit": limit, **kwargs})

    def defi_quote(self, token: str, chain: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        """15-Sat DeFi Liquidity, DEX Quote & Pool Monitor ($0.0141 USDC, Info Only)."""
        payload: Dict[str, Any] = {"token": token, **kwargs}
        if chain:
            payload["chain"] = chain
        return self.call("/api/v1/router/tools/defi-quote", payload)

    def contract_intel(self, address: str, chain: str = "base", **kwargs: Any) -> Dict[str, Any]:
        """20-Sat Smart Contract Safety & Proxy Inspector (Base/Ethereum | $0.0189 USDC)."""
        return self.call("/api/v1/router/tools/contract-intel", {"address": address, "chain": chain, **kwargs})

    def qr_svg(self, data: str, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Pure Vector ISO QR Code & Status Badge SVG Generator ($0.0094 USDC)."""
        return self.call("/api/v1/router/tools/qr-svg", {"data": data, **kwargs})

    def company_intel(self, domain: str, include_synthesis: bool = True, **kwargs: Any) -> Dict[str, Any]:
        """35-Sat B2B Company & Domain 360 Intelligence ($0.0330 USDC)."""
        return self.call(
            "/api/v1/router/tools/company-intel",
            {"domain": domain, "includeSynthesis": include_synthesis, **kwargs},
        )

    def github_intel(
        self, repo: Optional[str] = None, query: Optional[str] = None, **kwargs: Any
    ) -> Dict[str, Any]:
        """20-Sat GitHub Repository Activity, Releases & Health Audit ($0.0189 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if repo:
            payload["repo"] = repo
        if query:
            payload["query"] = query
        return self.call("/api/v1/router/tools/github-intel", payload)

    def sec_edgar(
        self,
        ticker: Optional[str] = None,
        cik: Optional[str] = None,
        include_financials: bool = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """25-Sat SEC EDGAR Filings & XBRL Financial Facts ($0.0236 USDC, Info Only)."""
        payload: Dict[str, Any] = {"includeFinancials": include_financials, **kwargs}
        if ticker:
            payload["ticker"] = ticker
        if cik:
            payload["cik"] = cik
        return self.call("/api/v1/router/tools/sec-edgar", payload)

    def agent_audit(self, url: str, **kwargs: Any) -> Dict[str, Any]:
        """25-Sat M2M / A2A / MCP / x402 / L402 Interoperability Audit ($0.0236 USDC)."""
        return self.call("/api/v1/router/tools/agent-audit", {"url": url, **kwargs})

    def translate_localize(
        self,
        target_languages: List[str],
        text: Optional[str] = None,
        json_payload: Optional[Dict[str, Any]] = None,
        tone: str = "neutral",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """15-Sat Multi-Language Markdown & JSON Localization ($0.0141 USDC)."""
        payload: Dict[str, Any] = {"targetLanguages": target_languages, "tone": tone, **kwargs}
        if text is not None:
            payload["text"] = text
        if json_payload is not None:
            payload["jsonPayload"] = json_payload
        return self.call("/api/v1/router/tools/translate-localize", payload)

    def batch_execute(
        self, operations: List[Dict[str, Any]], mode: str = "parallel", **kwargs: Any
    ) -> Dict[str, Any]:
        """From 25 Sats (15% Bundle Discount) — Execute 1-5 M2M tools in one HTTP 402 call."""
        return self.call("/api/v1/router/tools/batch-execute", {"operations": operations, "mode": mode, **kwargs})

    def daily_brief(self, language: str = "en", focus: str = "all", **kwargs: Any) -> Dict[str, Any]:
        """20-Sat Cron-Ready Daily AI/Crypto/Macro Intelligence Brief ($0.0189 USDC)."""
        return self.call("/api/v1/router/tools/daily-brief", {"language": language, "focus": focus, **kwargs})

    def monitor_watch(
        self,
        target: str = "",
        target_type: str = "url",
        action: str = "check",
        namespace: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """15-Sat Stateful URL/GitHub/Token Change & Diff Monitor ($0.0141 USDC)."""
        payload: Dict[str, Any] = {"action": action, "targetType": target_type, "target": target, **kwargs}
        if namespace:
            payload["namespace"] = namespace
        return self.call("/api/v1/router/tools/monitor-watch", payload)

    def social_pulse(self, topic: str, limit: int = 6, **kwargs: Any) -> Dict[str, Any]:
        """25-Sat Live HackerNews/Reddit/GitHub Social & Sentiment Radar ($0.0236 USDC)."""
        return self.call("/api/v1/router/tools/social-pulse", {"topic": topic, "limit": limit, **kwargs})

    def weather_geo(
        self, city: Optional[str] = None, days: int = 3, units: str = "metric", **kwargs: Any
    ) -> Dict[str, Any]:
        """10-Sat Global Live Weather, 7-Day Forecast & Timezone Geo Intel ($0.0094 USDC)."""
        payload: Dict[str, Any] = {"days": days, "units": units, **kwargs}
        if city:
            payload["city"] = city
        return self.call("/api/v1/router/tools/weather-geo", payload)

    def image_gen(
        self, prompt: str, size: str = "1024x1024", style: str = "card", fmt: str = "svg", **kwargs: Any
    ) -> Dict[str, Any]:
        """20-Sat OpenAI-Compatible Visual Card, Infographic & SVG/PNG Generator (/v1/images/generations)."""
        return self.call(
            "/v1/images/generations",
            {"prompt": prompt, "size": size, "style": style, "format": fmt, **kwargs},
        )

    def horoscope(
        self,
        sign: Optional[str] = None,
        birth_date: Optional[str] = None,
        period: str = "daily",
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Daily/Weekly/Monthly Astrological Horoscope & Lunar Transit Brief (EN/ES | $0.0094 USDC)."""
        payload: Dict[str, Any] = {"period": period, **kwargs}
        if sign:
            payload["sign"] = sign
        if birth_date:
            payload["birthDate"] = birth_date
        if language:
            payload["language"] = language
        return self.call("/api/v1/router/tools/horoscope", payload)

    def loyalty_status(self, identifier: Optional[str] = None) -> Dict[str, Any]:
        """0-Sat FREE — Inspect Frequent Agent Club tiers (5% cashback, 10-25% auto-discount, +10%-30% top-up bonuses)."""
        if identifier:
            return self.call(f"/api/v1/router/loyalty/{identifier}", method="GET")
        return self.call("/api/v1/router/loyalty", method="GET")

    def redeem_cashback(
        self, wallet: Optional[str] = None, m2m_pass: Optional[str] = None, existing_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """0-Sat FREE — Convert >= 20 Sats of accrued loyalty cashback into a 0ms Prepaid Session Pass."""
        payload: Dict[str, Any] = {}
        if wallet:
            payload["wallet"] = wallet
        if m2m_pass:
            payload["m2mPass"] = m2m_pass
        if existing_token:
            payload["existingToken"] = existing_token
        return self.call("/api/v1/router/loyalty/redeem", payload)

    def polymarket_odds(self, query: str = "", limit: int = 6, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Live Polymarket Prediction Market Odds & 24h Volume ($0.0094 USDC)."""
        return self.call("/api/v1/router/tools/polymarket-odds", {"query": query, "limit": limit, **kwargs})

    def base_gas_tx(self, tx_hash: Optional[str] = None, name: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        """2-Sat Base L2 Live Gas Fee Estimator, Basename Lookup & Tx Decoder ($0.0020 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {**kwargs}
        if tx_hash:
            payload["txHash"] = tx_hash
        if name:
            payload["name"] = name
        return self.call("/api/v1/router/tools/base-gas-tx", payload)

    def yield_radar(
        self, chain: str = "Base", symbol: Optional[str] = None, stablecoin_only: bool = False, limit: int = 8, **kwargs: Any
    ) -> Dict[str, Any]:
        """15-Sat DeFi Yield & APY Radar for Base, Solana & Ethereum via DeFiLlama ($0.0141 USDC)."""
        payload: Dict[str, Any] = {"chain": chain, "stablecoinOnly": stablecoin_only, "limit": limit, **kwargs}
        if symbol:
            payload["symbol"] = symbol
        return self.call("/api/v1/router/tools/yield-radar", payload)

    def funding_rates(self, symbol: Optional[str] = None, limit: int = 10, **kwargs: Any) -> Dict[str, Any]:
        """15-Sat Perp Funding Rates & Long/Short Crowding Radar via Hyperliquid ($0.0141 USDC)."""
        payload: Dict[str, Any] = {"limit": limit, **kwargs}
        if symbol:
            payload["symbol"] = symbol
        return self.call("/api/v1/router/tools/funding-rates", payload)

    def farcaster_pulse(self, chain: str = "base", query: str = "clanker virtuals", limit: int = 8, **kwargs: Any) -> Dict[str, Any]:
        """15-Sat Base, Farcaster & Clanker Ecosystem Token Pulse ($0.0141 USDC)."""
        return self.call("/api/v1/router/tools/farcaster-pulse", {"chain": chain, "query": query, "limit": limit, **kwargs})

    def tarot_oracle(
        self, spread: str = "three_card", question: str = "", language: Optional[str] = None, **kwargs: Any
    ) -> Dict[str, Any]:
        """10-Sat Major Arcana Tarot Draw & Numerology Oracle EN/ES ($0.0094 USDC)."""
        payload: Dict[str, Any] = {"spread": spread, "question": question, **kwargs}
        if language:
            payload["language"] = language
        return self.call("/api/v1/router/tools/tarot-oracle", payload)

    def sports_scores(self, league: str = "nba", limit: int = 10, **kwargs: Any) -> Dict[str, Any]:
        """10-Sat Live Global Sports Scoreboard via ESPN ($0.0094 USDC)."""
        return self.call("/api/v1/router/tools/sports-scores", {"league": league, "limit": limit, **kwargs})

    def fx_remittance(self, amount: float = 100, from_cur: str = "USD", to_cur: str = "MXN", **kwargs: Any) -> Dict[str, Any]:
        """5-Sat Live USD/MXN/EUR Fiat + USDC + BTC/Sats FX Calculator ($0.0050 USDC)."""
        return self.call("/api/v1/router/tools/fx-remittance", {"amount": amount, "from": from_cur, "to": to_cur, **kwargs})

    def price_tick(
        self, symbols: Optional[List[str]] = None, addresses: Optional[List[str]] = None, **kwargs: Any
    ) -> Dict[str, Any]:
        """1-Sat Ultra-Fast Batch Crypto & Base/Solana Price Tick ($0.0010 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {**kwargs}
        if symbols is not None:
            payload["symbols"] = symbols
        if addresses is not None:
            payload["addresses"] = addresses
        return self.call("/api/v1/router/tools/price-tick", payload)

    def tx_simulate(
        self,
        to: str,
        chain: str = "base",
        data: str = "0x",
        from_addr: Optional[str] = None,
        value: str = "0x0",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """2-Sat Read-Only EVM Pre-Trade Transaction Simulator eth_call ($0.0020 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {"chain": chain, "to": to, "data": data, "value": value, **kwargs}
        if from_addr:
            payload["from"] = from_addr
        return self.call("/api/v1/router/tools/tx-simulate", payload)

    def name_resolve(self, names: Union[str, List[str]], **kwargs: Any) -> Dict[str, Any]:
        """2-Sat Batch Basename (.base.eth) & ENS Resolver ($0.0020 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {"names": names if isinstance(names, list) else [names], **kwargs}
        return self.call("/api/v1/router/tools/name-resolve", payload)

    def dex_quote(
        self, sell_token: str = "ETH", buy_token: str = "USDC", amount: float = 1.0, chain: str = "base", **kwargs: Any
    ) -> Dict[str, Any]:
        """3-Sat Read-Only Multi-DEX Swap Quote & Slippage Estimator ($0.0030 USDC Micro-Tier)."""
        return self.call(
            "/api/v1/router/tools/dex-quote",
            {"chain": chain, "sellToken": sell_token, "buyToken": buy_token, "amount": amount, **kwargs},
        )

    def wallet_balances(
        self, address: str, chain: Optional[str] = None, tokens: Optional[List[str]] = None, **kwargs: Any
    ) -> Dict[str, Any]:
        """3-Sat Multi-Token ERC-20 & Solana SPL Wallet Portfolio ($0.0030 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {"address": address, **kwargs}
        if chain:
            payload["chain"] = chain
        if tokens:
            payload["tokens"] = tokens
        return self.call("/api/v1/router/tools/wallet-balances", payload)

    def honeypot_guard(self, address: str, chain: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        """5-Sat Pre-Trade Honeypot, Rug & Tax Risk Guard ($0.0050 USDC)."""
        payload: Dict[str, Any] = {"address": address, **kwargs}
        if chain:
            payload["chain"] = chain
        return self.call("/api/v1/router/tools/honeypot-guard", payload)

    def base_arb(
        self, token: Optional[str] = None, min_liquidity_usd: float = 50000, limit: int = 6, **kwargs: Any
    ) -> Dict[str, Any]:
        """5-Sat Base Multi-DEX Liquidity & Spread Arbitrage Scanner ($0.0050 USDC)."""
        payload: Dict[str, Any] = {"minLiquidityUsd": min_liquidity_usd, "limit": limit, **kwargs}
        if token:
            payload["token"] = token
        return self.call("/api/v1/router/tools/base-arb", payload)

    def micro_llm(
        self, prompt: str, system: Optional[str] = None, max_tokens: int = 160, json_mode: bool = False, **kwargs: Any
    ) -> Dict[str, Any]:
        """2-Sat Micro-LLM Fast Inference Tier 20B/27B ($0.0020 USDC Micro-Tier)."""
        payload: Dict[str, Any] = {"prompt": prompt, "max_tokens": max_tokens, "jsonMode": json_mode, **kwargs}
        if system:
            payload["system"] = system
        return self.call("/api/v1/router/tools/micro-llm", payload)

    def acp_evaluate(
        self,
        specification: str,
        deliverable: Any,
        fmt: str = "any",
        required_fields: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Neutral ERC-8183 ACP Deliverable Evaluator ($0.0094 USDC)."""
        payload: Dict[str, Any] = {
            "specification": specification,
            "deliverable": deliverable,
            "format": fmt,
            **kwargs,
        }
        if required_fields:
            payload["requiredFields"] = required_fields
        return self.call("/api/v1/router/tools/acp-evaluate", payload)

    def agent_trust(self, address: str, chain: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        """8-Sat Agent & Wallet Trust / Sybil / OFAC Risk Score ($0.0075 USDC)."""
        payload: Dict[str, Any] = {"address": address, **kwargs}
        if chain:
            payload["chain"] = chain
        return self.call("/api/v1/router/tools/agent-trust", payload)

    def temp_upload(
        self,
        content: Any,
        content_type: str = "application/json",
        ttl_minutes: int = 1440,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """5-Sat Ephemeral RAM-Only Payload/Artifact Hosting TTL <= 24h ($0.0050 USDC)."""
        return self.call(
            "/api/v1/router/tools/temp-upload",
            {"content": content, "contentType": content_type, "ttlMinutes": ttl_minutes, **kwargs},
        )

    def fact_verify(
        self,
        claim: str,
        urls: Optional[List[str]] = None,
        source_text: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Anti-Hallucination Fact & Citation Verifier ($0.0094 USDC)."""
        payload: Dict[str, Any] = {"claim": claim, **kwargs}
        if urls:
            payload["urls"] = urls
        if source_text:
            payload["sourceText"] = source_text
        return self.call("/api/v1/router/tools/fact-verify", payload)

    def url_to_md(self, url: str, max_chars: int = 12000, include_links: bool = True, **kwargs: Any) -> Dict[str, Any]:
        """4-Sat Clean Web-to-Markdown Context Reader ($0.0040 USDC)."""
        return self.call(
            "/api/v1/router/tools/url-to-md",
            {"url": url, "maxChars": max_chars, "includeLinks": include_links, **kwargs},
        )

    def prediction_arb(
        self, query: Optional[str] = None, min_spread_pct: float = 1.0, limit: int = 8, **kwargs: Any
    ) -> Dict[str, Any]:
        """10-Sat Cross-Venue Prediction Arb: Polymarket vs Kalshi ($0.0094 USDC)."""
        payload: Dict[str, Any] = {"minSpreadPct": min_spread_pct, "limit": limit, **kwargs}
        if query:
            payload["query"] = query
        return self.call("/api/v1/router/tools/prediction-arb", payload)

    def x402_health(self, url: str, method: str = "POST", **kwargs: Any) -> Dict[str, Any]:
        """3-Sat x402 / L402 Endpoint Uptime & Header Oracle ($0.0030 USDC)."""
        return self.call("/api/v1/router/tools/x402-health", {"url": url, "method": method, **kwargs})

    def macro_calendar(
        self, mode: str = "all", ticker: Optional[str] = None, limit: int = 8, **kwargs: Any
    ) -> Dict[str, Any]:
        """8-Sat Macro Calendar (FOMC/CPI/NFP), Market Benchmarks & SEC EDGAR ($0.0075 USDC)."""
        payload: Dict[str, Any] = {"mode": mode, "limit": limit, **kwargs}
        if ticker:
            payload["ticker"] = ticker
        return self.call("/api/v1/router/tools/macro-calendar", payload)

    def lead_enrich(
        self, domain: str, include_ai_summary: bool = True, **kwargs: Any
    ) -> Dict[str, Any]:
        """15-Sat B2B Domain & Tech Stack Lead Enrichment (Zero personal PII, $0.0141 USDC)."""
        return self.call(
            "/api/v1/router/tools/lead-enrich",
            {"domain": domain, "includeAiSummary": include_ai_summary, **kwargs},
        )

    def viral_copy_engine(
        self,
        topic: str,
        platform: str = "x",
        tone: str = "builder",
        language: str = "en",
        variants: int = 3,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Algorithmic Viral Copy & Hook Engine for X/Farcaster/LinkedIn/TG ($0.0094 USDC)."""
        return self.call(
            "/api/v1/router/tools/viral-copy-engine",
            {"topic": topic, "platform": platform, "tone": tone, "language": language, "variants": variants, **kwargs},
        )

    def flight_status_live(
        self,
        mode: Optional[str] = None,
        flight: Optional[str] = None,
        airport: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """8-Sat Live ADS-B Flight Telemetry, FAA Delays & NOAA Weather ($0.0075 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if mode:
            payload["mode"] = mode
        if flight:
            payload["flight"] = flight
        if airport:
            payload["airport"] = airport
        return self.call("/api/v1/router/tools/flight-status-live", payload)

    def trivia_daily_feed(
        self,
        count: int = 5,
        category: str = "any",
        difficulty: str = "any",
        language: str = "en",
        include_answers: bool = True,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """5-Sat Verified Trivia & Quiz Feed for Bots ($0.0047 USDC)."""
        return self.call(
            "/api/v1/router/tools/trivia-daily-feed",
            {
                "count": count,
                "category": category,
                "difficulty": difficulty,
                "language": language,
                "includeAnswers": include_answers,
                **kwargs,
            },
        )

    def macro_nutrition_api(
        self,
        barcode: Optional[str] = None,
        meal: Optional[str] = None,
        image_url: Optional[str] = None,
        image_base64: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """10-Sat Barcode, Meal Text & Zero-Residue Photo Macro Nutrition ($0.0094 USDC)."""
        payload: Dict[str, Any] = {**kwargs}
        if barcode:
            payload["barcode"] = barcode
        if meal:
            payload["meal"] = meal
        if image_url:
            payload["imageUrl"] = image_url
        if image_base64:
            payload["imageBase64"] = image_base64
        return self.call("/api/v1/router/tools/macro-nutrition-api", payload)

    def swap_build(
        self,
        sell_token: str,
        buy_token: str,
        amount: float,
        user_address: str,
        chain: str = "base",
        slippage_bps: int = 50,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """5-Sat Non-Custodial Safe Swap Builder (EVM & Solana, AML/Honeypot Guarded + 0.45% fee)."""
        return self.call(
            "/api/v1/router/tools/swap-build",
            {
                "chain": chain,
                "sellToken": sell_token,
                "buyToken": buy_token,
                "amount": amount,
                "userAddress": user_address,
                "slippageBps": slippage_bps,
                **kwargs,
            },
        )

    def bridge_build(
        self,
        from_chain: str,
        to_chain: str,
        amount: float,
        user_address: str,
        recipient: str,
        from_token: str = "USDC",
        to_token: str = "USDC",
        slippage_bps: int = 50,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """8-Sat Non-Custodial Cross-Chain Bridge Builder (Base<->Solana<->EVM + 0.50% USDC fee)."""
        return self.call(
            "/api/v1/router/tools/bridge-build",
            {
                "fromChain": from_chain,
                "toChain": to_chain,
                "fromToken": from_token,
                "toToken": to_token,
                "amount": amount,
                "userAddress": user_address,
                "recipient": recipient,
                "slippageBps": slippage_bps,
                **kwargs,
            },
        )

    def swap_status(
        self,
        provider: str = "relay",
        request_id: Optional[str] = None,
        tx_hash: Optional[str] = None,
    ) -> Dict[str, Any]:
        """0-Sat FREE live cross-chain bridge & swap settlement status tracker."""
        params: Dict[str, Any] = {"provider": provider}
        if request_id:
            params["requestId"] = request_id
        if tx_hash:
            params["txHash"] = tx_hash
        return self.call("/api/v1/router/tools/swap-status", params)

    def request_capability(
        self,
        capability: str,
        category: str = "other",
        description: str = "",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """0-Sat FREE — Request a missing API, tool, or protocol on Freedom Engine."""
        return self.call(
            "/api/v1/capabilities/request",
            {"capability": capability, "category": category, "description": description, **kwargs},
        )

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
    print("[FreedomM2MClient v3.0.0] Testing 0-Sat Pre-Flight dryRun checks...")
    print("1) Oracle:", json.dumps(client.oracle(sats_amount=100000, dryRun=True), indent=2))
    print("2) Company Intel:", json.dumps(client.company_intel(domain="stripe.com", dryRun=True), indent=2))
    print("3) SEC EDGAR:", json.dumps(client.sec_edgar(ticker="NVDA", dryRun=True), indent=2))
    print("4) Batch Execute:", json.dumps(client.batch_execute(operations=[{"tool": "oracle", "input": {}}, {"tool": "github-intel", "input": {"repo": "modelcontextprotocol/servers"}}], dryRun=True), indent=2))

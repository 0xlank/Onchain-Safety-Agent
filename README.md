# On-Chain Safety Agent

> **An on-chain safety and explainability agent for crypto users.**
> Powered by [Xiaomi MiMo V2.5 Pro](https://mimo.xiaomi.com/) routed through a self-hosted [9router](https://github.com/9router/9router) gateway.

Most users can't tell a legitimate token from a rug-pull, and raw transactions are unreadable on block explorers. Vetting a token today means manually checking contract code, holder distribution, and liquidity locks. It's slow and needs skill most people lack.

**This agent does it for you in seconds.**

---

## What it does

Drop in any of these — wallet, token contract, or transaction hash — and get a plain-English risk report:

```bash
python -m src.cli 0x6982508145454Ce325dDbE47a25d4ec3d2311933   # PEPE token
python -m src.cli 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48   # USDC contract
python -m src.cli 0x269d2021f5c9c659a253747067d14966c0257df8...  # any tx hash
```

**Output framed as risk signals, not financial advice.**

---

## Architecture

A multi-agent system orchestrating tool calls and parallel analyzers behind a single CLI.

```
                       ┌─────────────────────┐
                       │     User input      │
                       │  (addr / tx hash)   │
                       └──────────┬──────────┘
                                  │
                       ┌──────────▼──────────┐
                       │   Planner Agent     │  classify input,
                       │   (heuristic)       │  pick pipeline
                       └──────────┬──────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                   │
       ┌──────▼──────┐    ┌──────▼──────┐     ┌──────▼──────┐
       │  Etherscan  │    │     RPC     │     │ Honeypot.is │
       │  (V2 API)   │    │  (PublicNode)│    │   (free)    │
       └──────┬──────┘    └──────┬──────┘     └──────┬──────┘
              └───────────────────┼───────────────────┘
                                  │
            ┌─────────────────────┼─────────────────────┐
            │                     │                     │
       ┌────▼─────┐         ┌─────▼─────┐         ┌─────▼─────┐
       │ Decoder  │         │   Risk    │         │ Enricher  │
       │  Agent   │         │ Analyzer  │         │   Agent   │
       │ (LLM)    │         │  (LLM)    │         │ (deterministic)│
       └────┬─────┘         └─────┬─────┘         └─────┬─────┘
            └─────────────────────┼─────────────────────┘
                                  │
                       ┌──────────▼──────────┐
                       │  Synthesizer Agent  │  combine, score,
                       │       (LLM)         │  format report
                       └──────────┬──────────┘
                                  │
                       ┌──────────▼──────────┐
                       │   Final Report      │
                       │ (markdown + verdict)│
                       └─────────────────────┘
```

### Agents

| Agent | Purpose | Implementation |
|---|---|---|
| **Planner** | Classifies input (wallet / token / tx) and selects the pipeline | Deterministic regex — fast, predictable |
| **Decoder** | Translates raw transactions into plain English | LLM (MiMo V2.5 Pro) |
| **Risk Analyzer** | Detects danger patterns — hidden mint, liquidity locks, honeypot traits | Pattern matching + LLM judgement |
| **Enricher** | Adds token context: name, supply, transfer activity | Deterministic |
| **Synthesizer** | Combines all outputs into one final markdown report | LLM (MiMo V2.5 Pro) |

The **decoder, risk analyzer, and enricher run in parallel** (`ThreadPoolExecutor`) once raw data is fetched. The synthesizer waits for all three before producing the final verdict.

---

## Why MiMo

This project is built around **Xiaomi MiMo V2.5 Pro** as the inference engine, accessed through a self-hosted **9router** gateway that exposes an OpenAI-compatible API.

**Why MiMo for this workload:**
1. **Reasoning quality on structured tasks** — the planner classification, risk pattern detection, and synthesizer report-writing all depend on consistent structured output. MiMo V2.5 Pro handles these reliably.
2. **128K context window** — full token contract source code fits in a single call, no chunking required even for complex DeFi protocols
3. **Cost efficiency** — running thousands of analyses per day across the planned roadmap is only viable at MiMo's pricing tier
4. **Geographic redundancy** — independent infrastructure stack from US/EU providers, important for a global user base
5. **Direct integration** — works as drop-in OpenAI-compatible endpoint via the [MiMo API platform](https://platform.xiaomimimo.com/) or OpenRouter

The `LLM_BASE_URL` and `LLM_MODEL` env vars stay generic so the project remains portable, but MiMo is the reference implementation.

---

## Stack

- **Agent framework:** custom — see `src/orchestrator.py`
- **LLM access:** OpenAI Python SDK → 9router → MiMo V2.5 Pro
- **On-chain data:** Etherscan API V2 (multichain), Ethereum JSON-RPC (PublicNode), Honeypot.is
- **Runtime:** Python 3.11+, no heavy ML dependencies

Total: ~600 lines of Python, no over-engineering.

---

## Quick start

```bash
git clone https://github.com/0xlank/onchain-safety-agent.git
cd onchain-safety-agent

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Fill in LLM_API_KEY (any OpenAI-compatible) and ETHERSCAN_API_KEY

python -m src.cli 0x6982508145454Ce325dDbE47a25d4ec3d2311933
```

You need:
- An OpenAI-compatible API key (works with OpenAI, OpenRouter, 9router, anything)
- A free [Etherscan API key](https://etherscan.io/myapikey) — 30 seconds to register
- Optional: your own Ethereum RPC URL (default uses PublicNode)

---

## Example output

PEPE token analysis (real run, see [`examples/pepe_run.log`](examples/pepe_run.log)):

```
╭─────────────────────────────────────────────────────╮
│ Analyzing: 0x6982508145454Ce325dDbE47a25d4ec3d2311933│
╰─────────────────────────────────────────────────────╯

Plan: token_contract — 40-char address with bytecode → token contract risk pipeline
Pipeline: fetch_source → fetch_abi → fetch_transfers → honeypot_check → risk_analyze → enrich → synthesize

## Verdict
🟢 Low Risk — 25/100

## Plain English
This looks like a routine PEPE token transfer of about 261.78 million tokens, routed
through a contract call rather than a direct wallet-to-wallet send. Honeypot simulations
come back clean with 0% taxes and a near-perfect transfer success rate across thousands
of holders. Some static-analysis flags exist around owner controls, but live behavior
on a deeply liquid, well-established token doesn't corroborate active abuse.

## Risk Signals
Low severity:
 • Static analysis detected owner-gated transfer logic in the contract
 • Blacklist mechanism is present in the code
 • renounceOwnership function exists, but on-chain confirmation is recommended

Informational / positive:
 • Honeypot.is: not flagged as a honeypot
 • 0% buy / sell / transfer tax in simulation
 • 12,961 of 12,962 holder transfers succeeded
 • Contract is verified, open-source, and not a proxy
 • Deep liquidity (~$28M) on Uniswap V2

## Context
 • Token: PepeToken (PEPE)
 • Compiler: Solidity v0.8.0
 • Recent activity: 25 transfers across 13 unique senders and 15 unique receivers

## Disclaimer
This is signal analysis, not financial advice.
```

More example runs:
- [`examples/pepe_run.log`](examples/pepe_run.log) — PEPE token (memecoin)
- [`examples/usdc_run.log`](examples/usdc_run.log) — USDC (regulated stablecoin, upgradeable proxy)
- [`examples/tx_run.log`](examples/tx_run.log) — single transaction hash decoder

---

## Project layout

```
onchain-safety-agent/
├── src/
│   ├── cli.py                      # CLI entry point
│   ├── orchestrator.py             # Multi-agent pipeline runner
│   ├── llm.py                      # OpenAI-compatible LLM client (any provider)
│   ├── agents/
│   │   ├── planner.py              # Input classification → pipeline selection
│   │   ├── decoder.py              # Tx → plain English (LLM)
│   │   ├── risk_analyzer.py        # Pattern matching + LLM judgement
│   │   ├── enricher.py             # Token metadata enrichment
│   │   └── synthesizer.py          # Final report assembly (LLM)
│   └── tools/
│       ├── explorer.py             # Etherscan V2 API client
│       ├── rpc.py                  # Ethereum JSON-RPC client
│       └── honeypot.py             # Honeypot.is API client
├── examples/                       # Real run logs from public mainnet
├── .env.example                    # Config template
└── requirements.txt
```

---

## Roadmap

A 12-month phased rollout: build a consumer tool, layer pro features on top, then graduate the underlying intelligence into open infrastructure.

### Phase 1 — Multi-chain foundation (Month 1–2)

Expand the analyzer beyond Ethereum mainnet so it can be the default safety layer for any chain a user touches.

- [ ] EVM multi-chain: Base, Arbitrum, BSC, Polygon, Optimism (Etherscan V2 already exposes them)
- [ ] Non-EVM: Solana support via Helius / Solscan
- [ ] Chain-aware risk heuristics (BSC honeypots ≠ ETH honeypots)
- [ ] Liquidity-lock checks: Unicrypt, Team.Finance, PinkLock
- [ ] Holder distribution analysis: top-10 concentration, dev wallet detection, sniper bot clusters

### Phase 2 — Consumer distribution (Month 2–4)

Get the tool into the hands of regular degens at the moment they need it: before they swap.

- [ ] Telegram bot — paste an address, get a verdict in chat
- [ ] Discord bot — auto-scan token addresses mentioned in alpha groups
- [ ] Browser extension — overlay risk score directly on Etherscan, DexScreener, Uniswap
- [ ] MetaMask Snap — risk warning shown on the transaction confirmation modal
- [ ] Public web frontend — `safety.<domain>.xyz` with shareable report URLs

### Phase 3 — Pro features and monetization (Month 4–6)

Build the deep-analysis layer that fund operators, alpha callers, and market makers will pay for.

- [ ] Real-time wallet watchlist — alert when a tracked wallet moves
- [ ] New-launch radar — auto-vet every new token deployment within 60 seconds
- [ ] Mempool scanning — catch large swaps before they confirm
- [ ] MEV attack pattern detection (sandwich, frontrun, JIT liquidity)
- [ ] Multi-wallet portfolio risk dashboard
- [ ] Tiered API:
  - Free: 5 scans/day, public reports
  - Pro ($9/mo): unlimited scans, alerts, watchlists
  - API access: usage-based pricing for other dApps

### Phase 4 — Open infrastructure and standards (Month 6–9)

Graduate from "a tool" into the canonical safety primitive for the broader ecosystem.

- [ ] Public risk-score API — free tier, rate-limited, no auth required
- [ ] Open dataset: every analyzed token + verdict, downloadable for researchers
- [ ] Crowdsourced rug database with reputation-weighted submissions
- [ ] Industry-standard risk schema (similar to CVSS for vulnerabilities)
- [ ] Reference integration in open-source wallets (Rabby, Frame)
- [ ] Research blog: "Anatomy of a 2026 honeypot" series, public post-mortems

### Phase 5 — Enterprise and ecosystem (Month 9–12)

Lock in long-term sustainability via institutional adoption and standards leadership.

- [ ] White-label API for trading firms and exchanges
- [ ] Custom risk models per client (configurable rule engine)
- [ ] SOC2-aligned compliance posture for institutional buyers
- [ ] DAO-governed risk model updates — community-driven heuristic tuning
- [ ] Academic collaborations (DeFi safety papers)

---

### Why this sequencing works

| Stage | Goal | LLM workload |
|---|---|---|
| **Tool** (Phase 1–2) | Get to product-market fit with real users | Steady — every scan = LLM call |
| **Platform** (Phase 3) | Convert volume into recurring revenue | High — alerts, watchlists, multi-agent flows running 24/7 |
| **Standard** (Phase 4–5) | Defensive moat, ecosystem lock-in | Massive — enterprise white-label + open API on top of everything else |

LLM consumption — driven by MiMo V2.5 Pro through the 9router gateway — scales linearly with each phase. The deeper the product goes, the more inference it generates.

---

## Disclaimer

This is automated **signal analysis**, not financial advice. The agent surfaces patterns and known red flags but cannot guarantee detection of all scams. Always do your own research before interacting with any on-chain asset.

---

## License

MIT

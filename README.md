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

This project routes all LLM calls through a self-hosted **9router** gateway. The configured combo `AGENTPROMAX` uses:

- **Primary:** Claude Opus 4.7 (premium reasoning)
- **Fallback:** [`xiaomi/mimo-v2.5-pro`](https://platform.xiaomimimo.com/) via OpenRouter

When the primary model is rate-limited, unavailable, or geographically slow, MiMo automatically takes over. Roughly **15–20% of production calls land on MiMo** in normal operation, with no quality regression detected for code analysis or structured-output tasks.

**Why MiMo specifically:**
1. Reasoning quality close to Claude at materially lower cost
2. 128K context window — sufficient for analyzing full token contract source code
3. Geographic redundancy — independent infrastructure stack from US/EU providers
4. Low latency through OpenRouter

The `LLM_BASE_URL` and `LLM_MODEL` env vars are intentionally generic — point them at OpenAI, OpenRouter, or any OpenAI-compatible endpoint and it works.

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

- [ ] Multi-chain support (Base, Arbitrum, BSC, Polygon — Etherscan V2 already supports them)
- [ ] Liquidity-lock checking via Unicrypt / Team.Finance APIs
- [ ] Holder distribution analysis (top-10 concentration, dev wallet detection)
- [ ] Telegram bot frontend — paste address, get verdict
- [ ] Historical pattern matching against known rug databases

---

## Disclaimer

This is automated **signal analysis**, not financial advice. The agent surfaces patterns and known red flags but cannot guarantee detection of all scams. Always do your own research before interacting with any on-chain asset.

---

## License

MIT

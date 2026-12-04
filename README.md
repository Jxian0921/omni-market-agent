# Omni-Market Bilingual Visual Analyst (`US + Bursa Malaysia + Macro`)

Visual-first, bilingual (`中文 + English`) AI market & quarterly-report analyst powered by **Gemini 2.5 Flash**, **TradingView Multi-Market Scanner**, **Moomoo News & Bursa Notices**, and **SEC EDGAR** — zero Yahoo Finance, zero brokerage login required.

## Folder Structure
- `skills/omni-market-analyst/SKILL.md` — Master AI Skill & institutional workflow rules
- `skills/omni-market-analyst/references/` — 5 `.md` playbooks (Open-Universe Discovery & SpaceX proxies, Semicon & MedTech × Chip, Bursa Malaysia QRs, Gold/Silver/Oil/FX/Crypto, Earnings Forensics)
- `skills/omni-market-analyst/scripts/` — Deterministic Python data fetcher, PNG visual card renderer, and Core PATAMI / Beneish M-Score / DCF calculator
- `agent.py` — Main CLI & WhatsApp / Telegram visual card bot
- `.github/workflows/daily_omni_pulse.yml` — Cloud cron (`8:30 AM MYT` post-US close & `5:30 PM MYT` post-Bursa close)

## Quick Start (Laptop or Cloud)
```bash
pip install pillow
cp .env.example .env   # Add GEMINI_API_KEY + Telegram or WhatsApp credentials
python3 agent.py --mode pulse
```

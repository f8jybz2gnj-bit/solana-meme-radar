# Solana Meme Radar

Hourly research scanner for newly visible Solana tokens.

## What this starter does
- Checks DexScreener's latest token profiles and boosts.
- Keeps Solana tokens with recently created pairs.
- Collects market cap/FDV, liquidity, 24h volume, buys/sells and pair age when the API provides them.
- Scores candidates using transparent, simple heuristics.
- Prints up to two candidates; does not trade.

## Important limitations
This is a starter radar, not a guarantee of instant launch detection. The public data sources can be delayed or incomplete. This first version does **not** reliably identify creator wallets, full holder distribution, bundled buys, or coordinated wallets. Those require additional indexed on-chain data providers and should not be guessed.

## Run locally
Requires Python 3.11+.

```bash
pip install -r requirements.txt
python scanner.py
```

## Run hourly on GitHub
The included GitHub Actions workflow runs hourly. In your repository:
1. Upload all files from this ZIP to the repository root.
2. Open **Actions** and enable workflows if GitHub asks.
3. Open **Settings → Actions → General** and allow workflows to run.
4. The workflow prints its report in the run log.

## Optional Telegram alerts
Create a Telegram bot with BotFather and get your chat ID. Add these repository secrets:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

The workflow will send a message when candidates qualify.

## Research only
No wallet connection, private keys, swaps, or automatic trading are used.

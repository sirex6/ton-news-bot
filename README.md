# NFT Scanner — demo Telegram bot

This is a demonstration bot. It uses fictional NFT prices and does not connect to PORTAL/MRKT, real marketplaces, wallets, or trading.

## Render
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Health check: `/healthz`
- Required environment variable: `BOT_TOKEN`

Set `BOT_TOKEN` in Render Dashboard → service → Environment. Never commit tokens or paste them into chat. Revoke any token previously shared in chat through @BotFather and use a fresh one.

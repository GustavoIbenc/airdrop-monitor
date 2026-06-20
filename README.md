# Airdrop Monitor System

Automated airdrop monitoring and tracking system for Radit.

## Components

### 1. Database (`airdrops.db`)
- **protocols** - Tracked protocols with potential value ratings
- **airdrops** - Individual airdrop events with status tracking
- **interactions** - User wallet interactions (for tracking eligibility)
- **alerts** - Sent alert history

### 2. Scraper (`scraper.py`)
- CoinGecko trending coins (potential new protocols)
- DeFiLlama protocol database (TVL-based ranking)
- DeSci ecosystem protocols
- Checks for protocols without tokens (high airdrop potential)

### 3. Cron Monitor (`cron_runner.py`)
- Runs every 6 hours via Hermes cron
- Sends alerts to Telegram when new airdrops found
- Tracks pending claims

### 4. CLI Tool (`cli.py`)
```bash
python3 cli.py list              # List pending airdrops
python3 cli.py protocols         # List monitored protocols
python3 cli.py search <query>    # Search protocols
python3 cli.py add               # Add new protocol (interactive)
python3 cli.py claim <id>        # Mark airdrop as claimed
```

## How It Works

1. **Every 6 hours**, the cron job runs the scraper
2. Scraper checks multiple data sources for new protocols
3. New protocols without tokens are flagged as high potential
4. Alerts sent to Telegram with new findings
5. You view/claim airdrops using the CLI or reply to alerts

## Budget

- **Gas fees**: Only needed when actually interacting with protocols
- **Running cost**: $0 (runs locally, no API costs)
- **Time**: 5-10 minutes per week to approve claims

## Next Steps

1. ✅ Monitoring system active
2. ⬜ Set up wallet (MetaMask/Phantom)
3. ⬜ Fund wallet with gas fees ($50-100)
4. ⬜ Start interacting with protocols
5. ⬜ Track eligibility in database

## Files

```
~/airdrop-monitor/
├── db_schema.py      # Database initialization
├── monitor.py        # Core monitoring functions
├── scraper.py        # Web scraping logic
├── cron_runner.py    # Cron job script
├── cli.py            # Command-line interface
└── airdrops.db       # SQLite database
```

## Cron Job

- **Job ID**: 7376599c6b91
- **Schedule**: Every 6 hours
- **Delivery**: Telegram DM

View job: `hermes cron list`
Run now: `hermes cron run 7376599c6b91`

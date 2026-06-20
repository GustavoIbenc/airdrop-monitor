import requests
import json
import sqlite3
import os
from datetime import datetime, timedelta
import re

DB_PATH = os.path.expanduser("~/airdrop-monitor/airdrops.db")

SOURCES = {
    "ethereum": ["https://ethereum.org/en/airdrops/", "https://www.coingecko.com/en/categories/airdrops"],
    "base": ["https://www.base.org/ecosystem"],
    "arbitrum": ["https://arbitrum.io/ecosystem"],
    "solana": ["https://solana.com/ecosystem"]
}

KNOWN_PROTOCOLS = [
    {"name": "LayerZero", "chain": "multi", "status": "monitoring", "potential": "high", "halal": True, "reason": "Bridge infra, no riba"},
    {"name": "Starknet", "chain": "ethereum", "status": "monitoring", "potential": "high", "halal": True, "reason": "L2 infra, no riba"},
    {"name": "zkSync", "chain": "ethereum", "status": "monitoring", "potential": "high", "halal": True, "reason": "L2 infra, no riba"},
    {"name": "Scroll", "chain": "ethereum", "status": "monitoring", "potential": "medium", "halal": True, "reason": "L2 infra, no riba"},
    {"name": "Taiko", "chain": "ethereum", "status": "monitoring", "potential": "high", "halal": True, "reason": "L2 infra, no riba"},
    {"name": "Orbiter", "chain": "multi", "status": "monitoring", "potential": "medium", "halal": True, "reason": "Bridge, no riba"},
    {"name": "Avail", "chain": "multi", "status": "monitoring", "potential": "high", "halal": True, "reason": "Data availability layer"},
    {"name": "Jupiter", "chain": "solana", "status": "monitoring", "potential": "high", "halal": True, "reason": "DEX aggregator, no riba"},
    {"name": "Jito", "chain": "solana", "status": "monitoring", "potential": "high", "halal": True, "reason": "MEV/staking infra, no riba"},
    {"name": "Aave", "chain": "ethereum", "status": "monitoring", "potential": "medium", "halal": False, "reason": "Riba: interest-based lending"},
    {"name": "Compound", "chain": "ethereum", "status": "monitoring", "potential": "medium", "halal": False, "reason": "Riba: interest-based lending"},
    {"name": "Blast", "chain": "ethereum", "status": "monitoring", "potential": "high", "halal": False, "reason": "Yield from sequencer, gharar tinggi"},
    {"name": "Mantle", "chain": "ethereum", "status": "monitoring", "potential": "medium", "halal": False, "reason": "Yield-bearing, gharar"},
]

HARAM_KEYWORDS = {
    "aave": "Riba: lending/borrowing",
    "compound": "Riba: lending/borrowing",
    "maker": "Riba: CDP lending",
    "spark": "Riba: lending",
    "venus": "Riba: lending",
    "morpho": "Riba: lending",
    "euler": "Riba: lending",
    "ajna": "Riba: lending",
    "notional": "Riba: fixed-rate lending",
    "pendle": "Gharar: yield speculation",
    "gmx": "Gharar: leveraged perps",
    "dydx": "Gharar: leveraged perps",
    "synthetix": "Gharar: synthetic assets",
    "curve": "Doubtful: yield-bearing pools",
    "yearn": "Riba: yield aggregator",
    "lido": "Doubtful: liquid staking yield",
    "rocket pool": "Doubtful: liquid staking yield",
    "convex": "Riba: yield aggregator",
    "badger": "Riba: yield aggregator",
}

HALAL_KEYWORDS = {
    "layerzero": "Bridge infra",
    "zksync": "L2 infra",
    "starknet": "L2 infra",
    "scroll": "L2 infra",
    "taiko": "L2 infra",
    "linea": "L2 infra",
    "base": "L2 infra",
    "arbitrum": "L2 infra",
    "optimism": "L2 infra",
    "polygon": "L2 infra",
    "avail": "Data availability",
    "celestia": "Data availability",
    "wormhole": "Bridge infra",
    "hop": "Bridge infra",
    "across": "Bridge infra",
    "jupiter": "DEX aggregator",
    "uniswap": "DEX",
    "1inch": "DEX aggregator",
    "matcha": "DEX aggregator",
    "camelot": "DEX",
    "aerodrome": "DEX",
    "trader joe": "DEX",
    "raydium": "DEX",
    "orca": "DEX",
    "tensor": "NFT marketplace",
    "magic eden": "NFT marketplace",
    "orbiter": "Bridge infra",
    "meta mask": "Wallet",
    "brave": "Browser/wallet",
}

def classify_halal(name, chain, tvl=None, categories=""):
    """Classify protocol halal status"""
    name_lower = name.lower()
    cat_lower = str(categories).lower()
    
    for kw, reason in HARAM_KEYWORDS.items():
        if kw in name_lower:
            return (False, reason)
    
    for kw, reason in HALAL_KEYWORDS.items():
        if kw in name_lower:
            return (True, reason)
    
    if any(kw in cat_lower for kw in ("dex", "infrastructure", "bridge", "wallet", "tooling", "data", "nft marketplace")):
        return (True, None)
    
    return (None, None)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def add_protocol(name, chain, website=None, twitter=None, potential_value="medium", halal=None, halal_reason=None):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO protocols (name, chain, website, twitter, potential_value, halal, halal_reason) VALUES (?, ?, ?, ?, ?, ?, ?)',
              (name, chain, website, twitter, potential_value, halal, halal_reason))
    conn.commit()
    conn.close()

def add_airdrop(protocol_id, name, chain, requirements=None, estimated_value=None, source_url=None):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO airdrops (protocol_id, name, chain, requirements, estimated_value, source_url) VALUES (?, ?, ?, ?, ?, ?)',
              (protocol_id, name, chain, json.dumps(requirements), estimated_value, source_url))
    conn.commit()
    alert_id = c.lastrowid
    conn.close()
    return alert_id

def get_pending_airdrops(halal_only=False):
    conn = get_db()
    c = conn.cursor()
    if halal_only:
        c.execute('SELECT a.*, p.name as protocol_name FROM airdrops a LEFT JOIN protocols p ON a.protocol_id = p.id WHERE a.status IN ("new", "eligible") AND (p.halal = 1 OR p.halal IS NULL) ORDER BY a.created_at DESC')
    else:
        c.execute('SELECT a.*, p.name as protocol_name FROM airdrops a LEFT JOIN protocols p ON a.protocol_id = p.id WHERE a.status IN ("new", "eligible") ORDER BY a.created_at DESC')
    results = c.fetchall()
    conn.close()
    return [dict(row) for row in results]

def get_monitored_protocols(halal_only=False):
    conn = get_db()
    c = conn.cursor()
    if halal_only:
        c.execute('SELECT * FROM protocols WHERE status = "monitoring" AND (halal = 1 OR halal IS NULL) ORDER BY potential_value DESC')
    else:
        c.execute('SELECT * FROM protocols WHERE status = "monitoring" ORDER BY potential_value DESC')
    results = c.fetchall()
    conn.close()
    return [dict(row) for row in results]

def mark_claimed(airdrop_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE airdrops SET status = "claimed" WHERE id = ?', (airdrop_id,))
    conn.commit()
    conn.close()

def format_pending_summary(airdrops):
    if not airdrops:
        return "Tidak ada airdrop pending"
    summary = "PENDING AIRDROPS ({}):\n".format(len(airdrops))
    for i, a in enumerate(airdrops[:5], 1):
        summary += "{}. {} ({}) - {}\n".format(i, a['name'], a['chain'], a['status'])
    if len(airdrops) > 5:
        summary += "...dan {} lainnya\n".format(len(airdrops) - 5)
    return summary

if __name__ == "__main__":
    from db_schema import init_db
    init_db()
    for p in KNOWN_PROTOCOLS:
        add_protocol(p["name"], p["chain"], potential_value=p["potential"],
                     halal=p.get("halal"), halal_reason=p.get("reason"))
    halal_count = sum(1 for p in KNOWN_PROTOCOLS if p.get('halal'))
    haram_count = sum(1 for p in KNOWN_PROTOCOLS if p.get('halal') == False)
    print("Initialized {} protocols ({} halal, {} haram)".format(len(KNOWN_PROTOCOLS), halal_count, haram_count))

def format_airdrop_alert(airdrop):
    """Format airdrop info for Telegram alert"""
    return """**NEW AIRDROP ALERT**

**Protocol:** {}
**Chain:** {}
**Status:** {}
**Estimated Value:** {}

**Requirements:**
{}

**Source:** {}

Reply with /claim {} when you've completed the tasks""".format(
        airdrop['name'], airdrop['chain'], airdrop['status'],
        airdrop.get('estimated_value', 'Unknown'),
        airdrop.get('requirements', 'Check source'),
        airdrop.get('source_url', 'N/A'),
        airdrop['id'])

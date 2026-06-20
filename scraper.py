import requests
import json
import sqlite3
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.expanduser("~/airdrop-monitor"))
from monitor import get_db, add_airdrop, add_protocol, classify_halal, format_airdrop_alert

DB_PATH = os.path.expanduser("~/airdrop-monitor/airdrops.db")

def fetch_airdrops_coin_gecko():
    """Scrape CoinGecko trending - only show real airdrop candidates"""
    try:
        url = "https://api.coingecko.com/api/v3/search/trending"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            data = r.json()
            coins = data.get("coins", [])
            results = []
            # Skip well-known coins (BTC, SOL, ETH, etc.) - they're not airdrops
            skip_coins = {"bitcoin", "ethereum", "solana", "tether", "usd", "bnb", "xrp", "cardano", "dogecoin", "polkadot", "avalanche", "chainlink", "uniswap", "aave", "maker", "compound"}
            for coin in coins[:10]:
                item = coin.get("item", {})
                name = item.get("name", "")
                symbol = item.get("symbol", "").lower()
                score = item.get("score", 99)
                if name and symbol not in skip_coins and name.lower() not in skip_coins:
                    results.append({
                        "name": name,
                        "symbol": symbol.upper(),
                        "chain": "ethereum",
                        "potential": "medium"
                    })
            return results
    except Exception as e:
        print("CoinGecko error: {}".format(e))
    return []

def fetch_defillama_airdrops():
    """Scrape DeFiLlama for protocols without tokens"""
    try:
        url = "https://api.llama.fi/overview/markets?stablecoins=false"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            data = r.json()
            protocols = data.get("protocols", []) if isinstance(data, dict) else []
            results = []
            for p in protocols[:20]:
                name = p.get("name", "")
                chain = p.get("chain", "multi")
                tvl = p.get("tvl", 0)
                if name:
                    has_token = p.get("hasToken", False)
                    results.append({
                        "name": name,
                        "chain": chain.lower(),
                        "potential": "high" if not has_token and tvl > 10e6 else
                                     "medium" if not has_token else "low",
                        "has_token": has_token,
                        "tvl": tvl
                    })
            return results
    except Exception as e:
        print("DeFiLlama error: {}".format(e))
    return []

def fetch_defillama_new_protocols():
    """Fetch protocols that don't have tokens yet"""
    try:
        url = "https://api.llama.fi/protocols"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            protocols = r.json()
            results = []
            for p in sorted(protocols, key=lambda x: x.get("listedAt", 0), reverse=True)[:50]:
                name = p.get("name", "")
                chain = (p.get("chains") or [""])[0].lower()
                tvl = p.get("tvl", 0)
                has_token = p.get("symbol") is not None
                categories = p.get("category", "")
                
                if not has_token and tvl > 1e6:
                    results.append({
                        "name": name,
                        "chain": chain or "multi",
                        "tvl": tvl,
                        "potential": "high" if tvl > 50e6 else "medium",
                        "categories": categories
                    })
            return results
    except Exception as e:
        print("DeFiLlama protocols error: {}".format(e))
    return []

def check_desci_protocols():
    """Check DeSci protocols - only halal ones"""
    to_check = [
        {"name": "ResearchHub", "chains": ["ethereum"], "reason": "DeSci, existing token but may expand"},
    ]
    return to_check

def run_all_checks(quiet=False):
    """Run all scraping functions and return new findings - halal only"""
    all_new = []
    
    coin_gecko_hits = fetch_airdrops_coin_gecko()
    defillama_hits = fetch_defillama_new_protocols()
    defillama_overview = fetch_defillama_airdrops()
    desci_hits = check_desci_protocols()
    
    if not quiet:
        print("  CoinGecko trending: {} hits".format(len(coin_gecko_hits)))
        print("  DeFiLlama no-token: {} hits".format(len(defillama_hits)))
        print("  DeFiLlama overview: {} hits".format(len(defillama_overview)))
        print("  DeSci protocols: {} hits".format(len(desci_hits)))
    
    conn = get_db()
    c = conn.cursor()
    existing = set()
    for row in c.execute("SELECT name FROM protocols WHERE status != 'expired'"):
        existing.add(row[0].lower())
    
    new_protocols = []
    
    all_hits = defillama_hits + defillama_overview + coin_gecko_hits + desci_hits
    
    for hit in all_hits:
        name = hit["name"]
        if name.lower() not in existing:
            chain = hit.get("chain", "multi")
            potential = hit.get("potential", "medium")
            categories = hit.get("categories", "")
            tvl = hit.get("tvl", 0)
            
            # Classify halal status
            halal, halal_reason = classify_halal(name, chain, tvl, categories)
            
            # Skip haram protocols
            if halal is False:
                if not quiet:
                    print("  SKIP (haram): {} - {}".format(name, halal_reason))
                continue
            
            # Add to database
            add_protocol(name, chain, potential_value=potential, halal=halal, halal_reason=halal_reason)
            
            # Create airdrop entry
            requirements = "Use {} protocol - bridge, swap, or provide liquidity".format(name)
            estimated_value = "${:.1f}M TVL, no token yet".format(tvl/1e6) if tvl else "Unknown"
            
            aid = add_airdrop(
                None,
                "{} Airdrop".format(name),
                chain,
                requirements=requirements,
                estimated_value=estimated_value,
                source_url="https://defillama.com/protocol/{}".format(name.lower()) if "defillama" in str(hit) else None
            )
            
            new_protocols.append({
                "name": name,
                "chain": chain,
                "potential": potential,
                "estimated_value": estimated_value,
                "halal": halal,
                "halal_reason": halal_reason
            })
            
            if not quiet:
                status = "HALAL" if halal else "PERLU RISET"
                print("  NEW: {} ({}) - {} [{}]".format(name, chain, potential, status))
    
    conn.close()
    
    return {
        "new_count": len(new_protocols),
        "total_checked": len(all_hits),
        "protocols": new_protocols
    }

if __name__ == "__main__":
    results = run_all_checks()
    print("\nSummary: {} new halal protocols found out of {} checked".format(results['new_count'], results['total_checked']))
    if results['new_count'] > 0:
        print("\n--- New Findings ---")
        for p in results['protocols']:
            halal_tag = "HALAL" if p.get('halal') else "PERLU RISET"
            print("  {} | Chain: {} | Potential: {} | Value: {} | [{}]".format(
                p['name'], p['chain'], p['potential'], p['estimated_value'], halal_tag))

#!/usr/bin/env python3
"""
Airdrop Monitor CLI - View and manage airdrops
Usage: python3 airdrop_cli.py [command] [args]
Commands:
  list              List all pending airdrops
  protocols         List monitored protocols
  add               Add new protocol (interactive)
  claim <id>        Mark airdrop as claimed
  search <query>    Search protocols
"""
import sys
import os
import json
from datetime import datetime

sys.path.insert(0, os.path.expanduser("~/airdrop-monitor"))

from db_schema import init_db
from monitor import (
    get_pending_airdrops, 
    get_monitored_protocols, 
    mark_claimed,
    add_protocol,
    format_pending_summary
)

def cmd_list():
    """List all pending airdrops"""
    pending = get_pending_airdrops()
    if not pending:
        print("✅ No pending airdrops to claim")
        return
    
    print(f"\n📋 PENDING AIRDROPS ({len(pending)})\n")
    print("-" * 60)
    for a in pending:
        print(f"ID: {a['id']}")
        print(f"Name: {a['name']}")
        print(f"Chain: {a['chain']}")
        print(f"Status: {a['status']}")
        print(f"Value: {a.get('estimated_value', 'Unknown')}")
        print(f"Created: {a['created_at']}")
        print("-" * 60)
    
    print(f"\nTo mark as claimed: python3 airdrop_cli.py claim <id>")

def cmd_protocols():
    """List monitored protocols"""
    protocols = get_monitored_protocols()
    if not protocols:
        print("No protocols being monitored")
        return
    
    print(f"\n📊 MONITORED PROTOCOLS ({len(protocols)})\n")
    print("-" * 60)
    for p in protocols:
        print(f"{p['name']:20} | {p['chain']:10} | {p['potential_value']:8}")
    print("-" * 60)

def cmd_claim(airdrop_id):
    """Mark airdrop as claimed"""
    try:
        aid = int(airdrop_id)
        mark_claimed(aid)
        print(f"✅ Airdrop {aid} marked as claimed")
    except ValueError:
        print(f"❌ Invalid ID: {airdrop_id}")

def cmd_add():
    """Add a new protocol interactively"""
    print("Add new protocol to monitor:\n")
    name = input("Protocol name: ").strip()
    if not name:
        print("❌ Name required")
        return
    
    chain = input("Chain (ethereum/base/arbitrum/solana/multi): ").strip()
    if not chain:
        chain = "multi"
    
    potential = input("Potential (low/medium/high): ").strip()
    if not potential:
        potential = "medium"
    
    add_protocol(name, chain, potential_value=potential)
    print(f"✅ Added {name} to monitoring list")

def cmd_search(query):
    """Search protocols"""
    from monitor import get_db
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM protocols WHERE name LIKE ?', (f'%{query}%',))
    results = c.fetchall()
    conn.close()
    
    if not results:
        print(f"No protocols matching '{query}'")
        return
    
    print(f"\n🔍 Search results for '{query}':\n")
    for p in results:
        print(f"{p['name']} ({p['chain']}) - {p['potential_value']}")

def main():
    init_db()
    
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    cmd = sys.argv[1].lower()
    
    if cmd == "list":
        cmd_list()
    elif cmd == "protocols":
        cmd_protocols()
    elif cmd == "claim" and len(sys.argv) > 2:
        cmd_claim(sys.argv[2])
    elif cmd == "add":
        cmd_add()
    elif cmd == "search" and len(sys.argv) > 2:
        cmd_search(sys.argv[2])
    else:
        print(__doc__)

if __name__ == "__main__":
    main()

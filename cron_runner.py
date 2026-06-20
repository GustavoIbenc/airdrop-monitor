#!/usr/bin/env python3
"""
Airdrop Monitor - Cron Script
Runs periodically, checks for new airdrops, outputs alert message.
Designed to be run by Hermes cron with no_agent=True
"""
import sys
import os
import json
from datetime import datetime

# Add project to path
sys.path.insert(0, os.path.expanduser("~/airdrop-monitor"))

from db_schema import init_db
from scraper import run_all_checks
from monitor import get_pending_airdrops, get_monitored_protocols, format_pending_summary

def format_output(results, pending, protocols):
    """Format output for Telegram delivery"""
    lines = []
    
    # New findings section
    if results['new_count'] > 0:
        lines.append(f"🔔 **{results['new_count']} NEW POTENTIAL AIRDROPS FOUND**\n")
        for p in results['protocols']:
            lines.append(f"• **{p['name']}** ({p['chain']}) - {p['potential']}")
        lines.append("")
    
    # Pending claims section
    if pending:
        lines.append(f"📋 **PENDING CLAIMS ({len(pending)})**\n")
        for a in pending[:5]:
            lines.append(f"• **{a['name']}** ({a['chain']}) - {a['status']}")
        lines.append("")
    
    # Monitoring summary
    high_potential = [p for p in protocols if p.get('potential_value') == 'high']
    lines.append(f"📊 **MONITORING** - {len(protocols)} protocols total, {len(high_potential)} high potential")
    
    # Add action prompt if there are things to do
    if pending:
        lines.append(f"\n💡 Reply /airdrop to view and claim pending airdrops")
    
    return "\n".join(lines)

def main():
    # Ensure database exists
    init_db()
    
    # Run scraper
    print(f"[{datetime.now().isoformat()}] Starting airdrop monitor...")
    results = run_all_checks()
    
    # Get pending airdrops
    pending = get_pending_airdrops()
    
    # Get monitored protocols
    protocols = get_monitored_protocols()
    
    # Format output
    output = format_output(results, pending, protocols)
    
    # Output the message (will be delivered by Hermes cron)
    print(output)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

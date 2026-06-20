import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.expanduser("~/airdrop-monitor/airdrops.db")

def init_db():
    """Initialize database schema"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Protocols table - track potential airdrop protocols
    c.execute('''CREATE TABLE IF NOT EXISTS protocols (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        chain TEXT NOT NULL,
        website TEXT,
        twitter TEXT,
        discord TEXT,
        status TEXT DEFAULT 'monitoring',  -- monitoring, eligible, claimed, expired
        potential_value TEXT,  -- low, medium, high
        tasks_required TEXT,  -- JSON array of tasks
        last_checked TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Airdrops table - track specific airdrop events
    c.execute('''CREATE TABLE IF NOT EXISTS airdrops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        protocol_id INTEGER,
        name TEXT NOT NULL,
        chain TEXT NOT NULL,
        announced_at TIMESTAMP,
        claim_deadline TIMESTAMP,
        requirements TEXT,  -- JSON of requirements
        status TEXT DEFAULT 'new',  -- new, eligible, claimed, expired
        estimated_value TEXT,
        source_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (protocol_id) REFERENCES protocols(id)
    )''')
    
    # User interactions table - track what user has done
    c.execute('''CREATE TABLE IF NOT EXISTS interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        protocol_id INTEGER,
        airdrop_id INTEGER,
        action TEXT NOT NULL,  -- bridge, swap, lp, stake, testnet, etc.
        chain TEXT NOT NULL,
        tx_hash TEXT,
        amount TEXT,
        status TEXT DEFAULT 'pending',  -- pending, confirmed, failed
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (protocol_id) REFERENCES protocols(id),
        FOREIGN KEY (airdrop_id) REFERENCES airdrops(id)
    )''')
    
    # Alerts table - track sent alerts
    c.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,  -- new_airdrop, deadline, opportunity
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        sent_at TIMESTAMP,
        read_at TIMESTAMP
    )''')
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()

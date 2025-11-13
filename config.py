"""
Configuration file for DEX_OHLC data collection and rollup system.

Configure:
- Tokens to track (token address and chain)
- Database credentials (Supabase)
- Rollup timeframes to generate
"""

import os
from typing import List, Dict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ============================================================================
# Database Configuration
# ============================================================================
# Supabase credentials (can also be set via environment variables)
# Priority: environment variable > .env file > empty string
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# If not set via environment, set them here:
# SUPABASE_URL = "https://your-project.supabase.co"
# SUPABASE_KEY = "your-service-role-key"


# ============================================================================
# Tokens to Track
# ============================================================================
# List of Solana token contract addresses to collect price data for
# Just add token addresses here - all tokens are on Solana
TOKENS_TO_TRACK: List[str] = [
    # Add your Solana token addresses here
    "foRgE7d5FRtvQ2jf9yhV9Cnd1LMB3rxk6dpE7HYdzGk",  # Example token
    # "AnotherTokenAddressHere",
    # "YetAnotherTokenAddress",
]

# Default chain for all tokens (all tokens are on Solana)
DEFAULT_CHAIN = "solana"


# ============================================================================
# Rollup Timeframes
# ============================================================================
# Timeframes to generate from 1m data
# Options: "1m", "5m", "15m", "1h", "4h", "1d"
# 
# Note: "1m" converts price points to OHLC bars
# Other timeframes roll up 1m OHLC bars to higher timeframes
ROLLUP_TIMEFRAMES: List[str] = [
    "1m",   # Convert price points to 1m OHLC bars
    "5m",   # Roll up to 5-minute bars
    "15m",  # Roll up to 15-minute bars
    "1h",   # Roll up to 1-hour bars
    "4h",   # Roll up to 4-hour bars
    # "1d",   # Roll up to daily bars (optional)
]


# ============================================================================
# Data Collection Settings
# ============================================================================
# Collection interval in minutes (default: 1 minute)
COLLECTION_INTERVAL_MINUTES = 1

# Dexscreener API settings
DEXSCREENER_API_BASE = "https://api.dexscreener.com/latest/dex/tokens"
DEXSCREENER_TIMEOUT = 10  # seconds

# Batch size for API calls (Dexscreener limit is ~30 tokens per call)
# Note: We call individually per token, but this can be used for rate limiting
BATCH_SIZE = 30

# Delay between batches (seconds)
BATCH_DELAY_SECONDS = 1


# ============================================================================
# Database Table Names
# ============================================================================
# Table for raw 1-minute price points
TABLE_1M_PRICE_DATA = "lowcap_price_data_1m"

# Table for OHLC bars (all timeframes)
TABLE_OHLC_DATA = "lowcap_price_data_ohlc"


# ============================================================================
# Validation
# ============================================================================
def validate_config():
    """Validate configuration settings"""
    errors = []
    
    if not SUPABASE_URL:
        errors.append("SUPABASE_URL is not set (set via environment variable or in config.py)")
    
    if not SUPABASE_KEY:
        errors.append("SUPABASE_KEY is not set (set via environment variable or in config.py)")
    
    if not TOKENS_TO_TRACK:
        errors.append("TOKENS_TO_TRACK is empty - add at least one token address to track")
    
    for i, token_address in enumerate(TOKENS_TO_TRACK):
        if not isinstance(token_address, str) or not token_address.strip():
            errors.append(f"Token {i}: invalid token address (must be a non-empty string)")
    
    if not ROLLUP_TIMEFRAMES:
        errors.append("ROLLUP_TIMEFRAMES is empty - add at least one timeframe")
    
    valid_timeframes = ["1m", "5m", "15m", "1h", "4h", "1d"]
    for tf in ROLLUP_TIMEFRAMES:
        if tf not in valid_timeframes:
            errors.append(f"Invalid timeframe: {tf} (valid: {valid_timeframes})")
    
    return errors


if __name__ == "__main__":
    # Validate config when run directly
    errors = validate_config()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("✅ Configuration is valid")
        print(f"  - Tokens to track: {len(TOKENS_TO_TRACK)} on {DEFAULT_CHAIN}")
        print(f"  - Rollup timeframes: {', '.join(ROLLUP_TIMEFRAMES)}")
        print(f"  - Database URL: {SUPABASE_URL[:50]}..." if SUPABASE_URL else "  - Database URL: Not set")


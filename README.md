# DEX_OHLC - Dexscreener OHLCV Data Collection System

A simplified system for collecting price data from Dexscreener API and converting it to OHLCV (Open, High, Low, Close, Volume) data across multiple timeframes.

## Overview

This system consists of three main components:

1. **`config.py`** - Configuration file for tokens, database credentials, and rollup timeframes
2. **`collect_1m_data.py`** - Collects 1-minute price data from Dexscreener API
3. **`rollup_ohlc.py`** - Converts 1m price points to OHLC bars and rolls up to higher timeframes

## Setup

### 1. Create Virtual Environment and Install Dependencies

**Option A: Use the setup script (recommended)**
```bash
./setup.sh
```

**Option B: Manual setup**
```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# or
.venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Test API Connection

Before setting up the database, test that the Dexscreener API is working:

```bash
# Make sure venv is activated
source .venv/bin/activate

# Run test
python test_api.py
```

This will test the API with a sample token and show you the data format.

### 3. Configure Database

**Option A: Use .env file (recommended)**
```bash
# Copy the example file
cp .env.example .env

# Edit .env with your Supabase credentials
# SUPABASE_URL=https://your-project-id.supabase.co
# SUPABASE_KEY=your-service-role-key-here
```

**Option B: Environment variables**
```bash
export SUPABASE_URL="https://your-project.supabase.co"
export SUPABASE_KEY="your-service-role-key"
```

**Option C: Edit config.py directly**
```python
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_KEY = "your-service-role-key"
```

**Note:** Priority order: environment variable > .env file > config.py

### 4. Create Database Tables

Run the SQL schema file in your Supabase SQL editor:

Simply copy and paste the contents of `schema.sql` into your Supabase SQL editor and run it. This will create both tables with all necessary indexes.

### 5. Configure Tokens

Edit `config.py` to add the Solana token addresses you want to track:

```python
TOKENS_TO_TRACK = [
    "foRgE7d5FRtvQ2jf9yhV9Cnd1LMB3rxk6dpE7HYdzGk",  # Example token
    "AnotherTokenAddressHere",
    "YetAnotherTokenAddress",
]
```

All tokens are on Solana, so you just need to add the contract addresses.

## Usage

**Important:** Always activate the virtual environment first:
```bash
source .venv/bin/activate
```

### Test API Connection

Test that the Dexscreener API is working (doesn't require database):
```bash
python test_api.py
```

### Run Full System (Recommended)

Run the complete system with automatic collection and rollup:
```bash
python run_collector.py
```

This will:
- Collect 1m price data every minute
- Convert 1m price points to 1m OHLC bars every minute
- Roll up to higher timeframes automatically:
  - 5m: every 5 minutes
  - 15m: every 15 minutes
  - 1h: every hour
  - 4h: every 4 hours
  - 1d: every day

Press `Ctrl+C` to stop gracefully.

### Manual Operations (Optional)

**Collect 1-Minute Data Only:**

Run once:
```bash
python collect_1m_data.py
```

Run continuously (every minute):
```bash
python collect_1m_data.py --loop
```

**Rollup OHLC Data Only:**

Rollup all configured timeframes:
```bash
python rollup_ohlc.py
```

Rollup specific timeframe:
```bash
python rollup_ohlc.py --timeframe 1m
python rollup_ohlc.py --timeframe 15m
python rollup_ohlc.py --timeframe 1h
```

## How It Works

### Pair Selection

When Dexscreener returns multiple pairs for a token (e.g., 3 different DEX pairs), the system automatically selects **one best pair** using this logic:

1. **Filter by chain** - Only pairs on the specified chain (ethereum, base, bsc, solana)
2. **Prioritize native token pairs** - Prefer pairs where the quote token is the native token (WETH, SOL, BNB)
3. **Select highest liquidity** - Among native pairs, pick the one with highest USD liquidity
4. **Fallback** - If no native pairs, pick the pair with highest liquidity overall

This ensures consistent price data from the most liquid trading pair. The other pairs are ignored.

### Data Collection Flow

1. **`collect_1m_data.py`** fetches price data from Dexscreener API
   - Calls: `https://api.dexscreener.com/latest/dex/tokens/{token_address}`
   - Extracts: price_usd, price_native, volume, liquidity
   - Stores raw price points in `lowcap_price_data_1m` table

2. **`rollup_ohlc.py`** converts and rolls up data
   - **1m conversion**: Converts price points to 1m OHLC bars
     - Open = previous close (or first price)
     - Close = current price
     - High = max(open, close)
     - Low = min(open, close)
   - **Higher timeframes**: Rolls up 1m OHLC bars
     - Open = first bar's open
     - Close = last bar's close
     - High = max of all highs
     - Low = min of all lows
     - Volume = sum of all 1m volumes

### Supported Timeframes

- `1m` - 1-minute bars (converted from price points)
- `5m` - 5-minute bars (rolled up from 1m)
- `15m` - 15-minute bars (rolled up from 1m)
- `1h` - 1-hour bars (rolled up from 1m)
- `4h` - 4-hour bars (rolled up from 1m)
- `1d` - Daily bars (rolled up from 1m)

### Supported Chains

- `ethereum` - Ethereum mainnet
- `base` - Base L2
- `bsc` - Binance Smart Chain
- `solana` - Solana

## Scheduling

For production use, you can schedule these scripts using cron or a task scheduler:

**Cron example** (collect every minute, rollup every 15 minutes):
```cron
# Collect 1m data every minute
* * * * * cd /path/to/DEX_OHLC && python collect_1m_data.py

# Rollup 1m OHLC every minute
* * * * * cd /path/to/DEX_OHLC && python rollup_ohlc.py --timeframe 1m

# Rollup 15m every 15 minutes
*/15 * * * * cd /path/to/DEX_OHLC && python rollup_ohlc.py --timeframe 15m

# Rollup 1h every hour
0 * * * * cd /path/to/DEX_OHLC && python rollup_ohlc.py --timeframe 1h
```

## Configuration Options

Edit `config.py` to customize:

- **`TOKENS_TO_TRACK`** - List of tokens to collect data for
- **`ROLLUP_TIMEFRAMES`** - Which timeframes to generate
- **`COLLECTION_INTERVAL_MINUTES`** - How often to collect data
- **`SUPABASE_URL`** and **`SUPABASE_KEY`** - Database credentials

## Validation

Check your configuration:
```bash
python config.py
```

This will validate your settings and report any errors.

## Notes

- The system prioritizes native token pairs (WETH, SOL, BNB) when multiple pairs are available
- Volume is stored as 24h volume from Dexscreener (1m volume change calculation can be added)
- The system uses upsert operations to handle duplicate timestamps gracefully
- All timestamps are stored in UTC

## Troubleshooting

**No data collected:**
- Check that tokens are correctly configured in `config.py`
- Verify Supabase credentials are correct
- Check that database tables exist

**Rollup not working:**
- Ensure you have 1m price data collected first
- Check that `1m` is in your `ROLLUP_TIMEFRAMES` list
- Verify database permissions

**API errors:**
- Dexscreener API has rate limits - the system includes delays between batches
- Check your internet connection
- Verify token addresses are correct


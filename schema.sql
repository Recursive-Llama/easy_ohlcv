-- DEX_OHLC Database Schema
-- Run this SQL in your Supabase SQL editor to create the required tables

-- ============================================================================
-- Table 1: Raw 1-Minute Price Points
-- ============================================================================
-- Stores raw price data collected from Dexscreener API
-- This is the source data that gets converted to OHLC bars

CREATE TABLE IF NOT EXISTS public.lowcap_price_data_1m (
  token_contract    TEXT NOT NULL,
  chain            TEXT NOT NULL,
  timestamp        TIMESTAMPTZ NOT NULL,
  
  -- Price data (raw price points)
  price_native     NUMERIC NOT NULL,  -- Price in native token units
  price_usd        NUMERIC NOT NULL,  -- Price in USD
  
  -- Volume (if available)
  volume           NUMERIC,           -- 5-minute rolling volume from Dexscreener (for 5m rollups)
  volume_1m        NUMERIC,           -- Calculated 1-minute volume (m5/5)
  volume_1h        NUMERIC,           -- 1-hour volume from Dexscreener (for 1h rollups)
  volume_6h        NUMERIC,           -- 6-hour volume from Dexscreener (for 4h rollups)
  volume_24h       NUMERIC,           -- 24-hour volume from Dexscreener (for 1d rollups)
  
  -- Metadata
  source           TEXT DEFAULT 'dexscreener',
  created_at       TIMESTAMPTZ DEFAULT NOW(),
  
  PRIMARY KEY (token_contract, chain, timestamp)
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_lowcap_price_1m_token_ts 
  ON public.lowcap_price_data_1m (token_contract, chain, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_lowcap_price_1m_ts 
  ON public.lowcap_price_data_1m (timestamp DESC);

-- Composite index for rollup queries (grouping by token+chain, ordering by time)
CREATE INDEX IF NOT EXISTS idx_lowcap_price_1m_token_chain_ts 
  ON public.lowcap_price_data_1m (token_contract, chain, timestamp DESC);

-- Comments
COMMENT ON TABLE public.lowcap_price_data_1m IS 'Raw 1-minute price points for tokens (rolled up to OHLC bars)';
COMMENT ON COLUMN public.lowcap_price_data_1m.price_native IS 'Price in native token units (for execution)';
COMMENT ON COLUMN public.lowcap_price_data_1m.price_usd IS 'Price in USD (for analysis)';
COMMENT ON COLUMN public.lowcap_price_data_1m.volume IS 'Volume for this 1-minute period (optional, may be null)';
COMMENT ON COLUMN public.lowcap_price_data_1m.source IS 'Data source: dexscreener, external, etc.';


-- ============================================================================
-- Table 2: OHLC Bars (All Timeframes)
-- ============================================================================
-- Stores OHLC (Open, High, Low, Close) bars for all timeframes
-- Generated from 1m price points or rolled up from 1m OHLC bars

CREATE TABLE IF NOT EXISTS public.lowcap_price_data_ohlc (
  token_contract    TEXT NOT NULL,
  chain            TEXT NOT NULL,
  timeframe        TEXT NOT NULL,  -- '1m', '5m', '15m', '1h', '4h', '1d'
  timestamp        TIMESTAMPTZ NOT NULL,
  
  -- Native prices (for decisions)
  open_native      NUMERIC NOT NULL,
  high_native      NUMERIC NOT NULL,
  low_native       NUMERIC NOT NULL,
  close_native     NUMERIC NOT NULL,
  
  -- USD prices (for analysis)
  open_usd         NUMERIC NOT NULL,
  high_usd         NUMERIC NOT NULL,
  low_usd          NUMERIC NOT NULL,
  close_usd        NUMERIC NOT NULL,
  
  -- Volume (sum of 1m volumes for timeframe)
  volume           NUMERIC NOT NULL,
  
  -- Metadata
  source           TEXT DEFAULT 'rollup',
  created_at       TIMESTAMPTZ DEFAULT NOW(),
  
  PRIMARY KEY (token_contract, chain, timeframe, timestamp)
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_lowcap_ohlc_token_timeframe_ts 
  ON public.lowcap_price_data_ohlc (token_contract, timeframe, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_lowcap_ohlc_timeframe_ts 
  ON public.lowcap_price_data_ohlc (timeframe, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_lowcap_ohlc_token_ts 
  ON public.lowcap_price_data_ohlc (token_contract, timestamp DESC);

-- Comments
COMMENT ON TABLE public.lowcap_price_data_ohlc IS 'Multi-timeframe OHLCV data for tokens';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.timeframe IS 'Timeframe: 1m, 5m, 15m, 1h, 4h, 1d';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.open_native IS 'Opening price in native token units';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.high_native IS 'Highest price in native token units';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.low_native IS 'Lowest price in native token units';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.close_native IS 'Closing price in native token units';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.open_usd IS 'Opening price in USD';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.high_usd IS 'Highest price in USD';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.low_usd IS 'Lowest price in USD';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.close_usd IS 'Closing price in USD';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.volume IS 'Total volume for the timeframe (sum of 1m volumes)';
COMMENT ON COLUMN public.lowcap_price_data_ohlc.source IS 'Data source: rollup, 1m_conversion, external, etc.';


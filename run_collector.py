#!/usr/bin/env python3
"""
Main Runner for DEX_OHLC Collection and Rollup

Runs both data collection and OHLC rollup on scheduled intervals:
- Collects 1m price data every minute
- Converts 1m price points to 1m OHLC bars every minute
- Rolls up to higher timeframes at their respective intervals
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime, timezone
from typing import Optional

from collect_1m_data import DexscreenerCollector
from rollup_ohlc import OHLCRollup
import config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
running = True


def signal_handler(sig, frame):
    """Handle shutdown signals"""
    global running
    logger.info("Shutdown signal received, stopping...")
    running = False


async def collect_1m_data_job(collector: DexscreenerCollector):
    """Collect 1-minute price data"""
    try:
        logger.info("Running 1m data collection...")
        results = collector.collect_prices()
        logger.info(f"Collection complete: {results['collected']} collected, {results['errors']} errors")
    except Exception as e:
        logger.error(f"Error in 1m data collection: {e}")


async def convert_1m_ohlc_job(rollup: OHLCRollup):
    """Convert 1m price points to 1m OHLC bars (runs immediately after collection)"""
    try:
        written = rollup.rollup_timeframe("1m")
        if written > 0:
            logger.info(f"Converted {written} price points to 1m OHLC bars")
    except Exception as e:
        logger.error(f"Error in 1m OHLC conversion: {e}")


async def check_rollup_boundaries(rollup: OHLCRollup):
    """Check if we're at any rollup boundaries and process them"""
    try:
        now = datetime.now(tz=timezone.utc)
        
        # Check each timeframe (except 1m which is handled separately)
        for timeframe in config.ROLLUP_TIMEFRAMES:
            if timeframe == "1m":
                continue
            
            written = rollup.rollup_timeframe(timeframe, now)
            if written > 0:
                logger.info(f"Created {written} {timeframe} bar(s) at boundary")
    except Exception as e:
        logger.error(f"Error checking rollup boundaries: {e}")


async def schedule_job(interval_seconds: int, job_func, *args):
    """Schedule a job to run at regular intervals"""
    while running:
        try:
            await job_func(*args)
            await asyncio.sleep(interval_seconds)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in scheduled job: {e}")
            await asyncio.sleep(interval_seconds)


async def main():
    """Main async function"""
    global running
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=" * 60)
    logger.info("Starting DEX_OHLC Collection and Rollup System")
    logger.info("=" * 60)
    logger.info(f"Tokens to track: {len(config.TOKENS_TO_TRACK)} on {config.DEFAULT_CHAIN}")
    logger.info(f"Rollup timeframes: {', '.join(config.ROLLUP_TIMEFRAMES)}")
    logger.info("=" * 60)
    
    # Initialize components
    try:
        collector = DexscreenerCollector()
        rollup = OHLCRollup()
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        sys.exit(1)
    
    # Create tasks for scheduled jobs
    tasks = []
    
    # 1. Collect 1m data every minute, then immediately convert to 1m OHLC
    async def collect_and_convert():
        """Collect price data and immediately convert to 1m OHLC"""
        await collect_1m_data_job(collector)
        await asyncio.sleep(1)  # Small delay to ensure data is stored
        await convert_1m_ohlc_job(rollup)
    
    collection_interval = config.COLLECTION_INTERVAL_MINUTES * 60
    tasks.append(asyncio.create_task(
        schedule_job(collection_interval, collect_and_convert)
    ))
    logger.info(f"Scheduled 1m data collection + conversion (every {config.COLLECTION_INTERVAL_MINUTES} minute(s))")
    
    # 2. Check rollup boundaries every minute (to catch :00, :15, :30, :45, etc.)
    tasks.append(asyncio.create_task(
        schedule_job(60, check_rollup_boundaries, rollup)  # Check every minute
    ))
    logger.info("Scheduled rollup boundary checks (every minute)")
    
    # Don't run initial collection - let the scheduled job handle it
    # This avoids double-calling at startup
    logger.info("All jobs scheduled. System running...")
    logger.info("First collection will happen in 1 minute...")
    logger.info("Press Ctrl+C to stop")
    
    # Wait for all tasks
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        pass
    
    logger.info("Shutting down...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


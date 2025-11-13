#!/usr/bin/env python3
"""
Test Dexscreener API Connection

Tests the Dexscreener API with a specific token to verify:
- API connectivity
- Data format
- Price extraction logic

Does NOT save to database - just tests the API call and data parsing.
"""

import json
import requests
from typing import Dict, Optional, List
from datetime import datetime, timezone


# Test token
TEST_TOKEN = "foRgE7d5FRtvQ2jf9yhV9Cnd1LMB3rxk6dpE7HYdzGk"
DEXSCREENER_API_BASE = "https://api.dexscreener.com/latest/dex/tokens"


def test_dexscreener_api(token_address: str) -> bool:
    """
    Test Dexscreener API with a token address
    
    Args:
        token_address: Token contract address to test
        
    Returns:
        True if successful, False otherwise
    """
    print(f"🔍 Testing Dexscreener API for token: {token_address}")
    print("=" * 60)
    
    try:
        # Make API call
        url = f"{DEXSCREENER_API_BASE}/{token_address}"
        print(f"📡 Calling: {url}")
        
        response = requests.get(url, timeout=10)
        
        if not response.ok:
            print(f"❌ API Error: HTTP {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            return False
        
        data = response.json()
        
        # Check if we have pairs
        pairs = data.get('pairs', [])
        if not pairs:
            print("❌ No pairs found in response")
            print(f"   Response: {json.dumps(data, indent=2)[:500]}")
            return False
        
        print(f"✅ API call successful")
        print(f"   Found {len(pairs)} pair(s)")
        print()
        
        # Display pair information
        print("📊 Pair Information:")
        print("-" * 60)
        
        for i, pair in enumerate(pairs[:5], 1):  # Show first 5 pairs
            print(f"\nPair {i}:")
            print(f"  Chain: {pair.get('chainId', 'N/A')}")
            print(f"  DEX: {pair.get('dexId', 'N/A')}")
            print(f"  Pair Address: {pair.get('pairAddress', 'N/A')[:20]}...")
            
            base_token = pair.get('baseToken', {})
            quote_token = pair.get('quoteToken', {})
            
            print(f"  Base Token: {base_token.get('symbol', 'N/A')} ({base_token.get('address', 'N/A')[:20]}...)")
            print(f"  Quote Token: {quote_token.get('symbol', 'N/A')} ({quote_token.get('address', 'N/A')[:20]}...)")
            
            price_usd = pair.get('priceUsd', 'N/A')
            price_native = pair.get('priceNative', 'N/A')
            liquidity = pair.get('liquidity', {}).get('usd', 'N/A')
            volume_24h = pair.get('volume', {}).get('h24', 'N/A')
            
            print(f"  Price USD: ${price_usd}")
            print(f"  Price Native: {price_native}")
            print(f"  Liquidity USD: ${liquidity:,.2f}" if isinstance(liquidity, (int, float)) else f"  Liquidity USD: {liquidity}")
            print(f"  Volume 24h: ${volume_24h:,.2f}" if isinstance(volume_24h, (int, float)) else f"  Volume 24h: {volume_24h}")
        
        if len(pairs) > 5:
            print(f"\n  ... and {len(pairs) - 5} more pairs")
        
        print()
        print("=" * 60)
        
        # Test price extraction logic
        print("\n🧪 Testing Price Extraction Logic:")
        print("-" * 60)
        
        # Find Solana pairs (assuming this is a Solana token)
        solana_pairs = [p for p in pairs if p.get('chainId', '').lower() == 'solana']
        
        if solana_pairs:
            print(f"✅ Found {len(solana_pairs)} Solana pair(s)")
            best_pair = get_best_pair(solana_pairs, 'solana', token_address)
            
            if best_pair:
                price_data = extract_price_data(best_pair, token_address, 'solana')
                if price_data:
                    print("\n✅ Price extraction successful:")
                    print(f"   Price USD: ${price_data['price_usd']:.6f}")
                    print(f"   Price Native: {price_data['price_native']:.6f}")
                    print(f"   Volume: {price_data.get('volume', 'N/A')}")
                    print(f"   Quote Token: {price_data.get('quote_token', 'N/A')}")
                    return True
                else:
                    print("❌ Failed to extract price data")
                    return False
            else:
                print("❌ Could not find suitable pair")
                return False
        else:
            print(f"⚠️  No Solana pairs found. Available chains: {set(p.get('chainId', 'N/A') for p in pairs)}")
            # Try with first available chain
            if pairs:
                first_pair = pairs[0]
                chain_id = first_pair.get('chainId', 'unknown')
                print(f"   Trying with chain: {chain_id}")
                chain_pairs = [p for p in pairs if p.get('chainId', '').lower() == chain_id.lower()]
                if chain_pairs:
                    best_pair = get_best_pair(chain_pairs, chain_id.lower(), token_address)
                    if best_pair:
                        price_data = extract_price_data(best_pair, token_address, chain_id.lower())
                        if price_data:
                            print("\n✅ Price extraction successful:")
                            print(f"   Price USD: ${price_data['price_usd']:.6f}")
                            print(f"   Price Native: {price_data['price_native']:.6f}")
                            print(f"   Volume: {price_data.get('volume', 'N/A')}")
                            return True
        
        return False
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def get_best_pair(pairs: List[Dict], chain: str, token_contract: str) -> Optional[Dict]:
    """Get the best pair, prioritizing native token pairs"""
    if not pairs:
        return None
    
    # Native token addresses for each chain
    native_addresses = {
        'ethereum': '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2',  # WETH
        'base': '0x4200000000000000000000000000000000000006',      # WETH
        'bsc': '0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c',       # WBNB
        'solana': 'So11111111111111111111111111111111111111112',    # SOL
    }
    
    native_address = native_addresses.get(chain.lower())
    
    # Prioritize native token pairs (quote token)
    if native_address:
        native_pairs = [
            p for p in pairs 
            if p.get('quoteToken', {}).get('address', '').lower() == native_address.lower()
        ]
        
        if native_pairs:
            # Return pair with highest liquidity
            return max(native_pairs, key=lambda p: p.get('liquidity', {}).get('usd', 0))
    
    # Fallback: return pair with highest liquidity
    return max(pairs, key=lambda p: p.get('liquidity', {}).get('usd', 0))


def extract_price_data(pair: Dict, token_contract: str, chain: str) -> Optional[Dict]:
    """Extract price data from Dexscreener pair data"""
    try:
        base_token = pair.get('baseToken', {})
        quote_token = pair.get('quoteToken', {})
        
        # Determine if token is base or quote
        is_base_token = base_token.get('address', '').lower() == token_contract.lower()
        
        if is_base_token:
            # Token is base token
            price_native = float(pair.get('priceNative', 0))
            price_usd = float(pair.get('priceUsd', 0))
            quote_symbol = quote_token.get('symbol', 'UNKNOWN')
        else:
            # Token is quote token, need to invert price
            price_native_raw = float(pair.get('priceNative', 1))
            price_usd_raw = float(pair.get('priceUsd', 1))
            price_native = 1.0 / price_native_raw if price_native_raw > 0 else 0
            price_usd = 1.0 / price_usd_raw if price_usd_raw > 0 else 0
            quote_symbol = base_token.get('symbol', 'UNKNOWN')
        
        # Get volume (24h volume from Dexscreener)
        volume_24h = float(pair.get('volume', {}).get('h24', 0))
        
        return {
            'token_contract': token_contract,
            'chain': chain.lower(),
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'price_usd': price_usd,
            'price_native': price_native,
            'volume': volume_24h,
            'quote_token': quote_symbol,
            'source': 'dexscreener'
        }
        
    except Exception as e:
        print(f"Error extracting price data: {e}")
        return None


def main():
    """Main test function"""
    print("🧪 Dexscreener API Test")
    print("=" * 60)
    print()
    
    success = test_dexscreener_api(TEST_TOKEN)
    
    print()
    print("=" * 60)
    if success:
        print("✅ Test PASSED - API is working correctly")
    else:
        print("❌ Test FAILED - Check errors above")
    
    return 0 if success else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())


#!/usr/bin/env python3
"""
Congressional Bills Scraper
Download and index bills from Congress.gov
API: https://api.congress.gov/v3/
Requires API key from: https://api.congress.gov/sign-up/
"""

import requests
import os
from pathlib import Path
from typing import List, Dict, Optional

class CongressScraper:
    def __init__(self, api_key: Optional[str] = None, cache_dir: str = "./congress_cache"):
        self.api_key = api_key or os.getenv('CONGRESS_API_KEY')
        if not self.api_key:
            raise ValueError("Congress API key required. Get one at https://api.congress.gov/sign-up/")
        
        self.base_url = "https://api.congress.gov/v3"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def search_bills(self, 
                     query: str,
                     congress: int = 118,  # Current congress
                     limit: int = 20) -> List[Dict]:
        """Search bills by keyword"""
        url = f"{self.base_url}/bill/{congress}"
        
        params = {
            'api_key': self.api_key,
            'format': 'json',
            'limit': limit,
        }
        
        print(f"Searching Congress {congress} bills for: {query}")
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        data = resp.json()
        bills = data.get('bills', [])
        
        # Filter by query in title
        filtered = [b for b in bills if query.lower() in b.get('title', '').lower()]
        
        print(f"Found {len(filtered)} matching bills")
        return filtered
    
    def get_bill_details(self, congress: int, bill_type: str, bill_number: int) -> Dict:
        """Get detailed bill information"""
        url = f"{self.base_url}/bill/{congress}/{bill_type}/{bill_number}"
        
        params = {
            'api_key': self.api_key,
            'format': 'json'
        }
        
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        return resp.json()
    
    def get_bill_text(self, congress: int, bill_type: str, bill_number: int) -> Optional[str]:
        """Get bill text URL"""
        url = f"{self.base_url}/bill/{congress}/{bill_type}/{bill_number}/text"
        
        params = {
            'api_key': self.api_key,
            'format': 'json'
        }
        
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        data = resp.json()
        text_versions = data.get('textVersions', [])
        
        if text_versions:
            # Get most recent version
            latest = text_versions[0]
            formats = latest.get('formats', [])
            
            # Prefer PDF
            for fmt in formats:
                if fmt.get('type') == 'PDF':
                    return fmt.get('url')
            
            # Fallback to any format
            if formats:
                return formats[0].get('url')
        
        return None
    
    def download_bill_pdf(self, pdf_url: str, bill_id: str, title: str) -> Optional[Path]:
        """Download bill PDF"""
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:100]
        output_path = self.cache_dir / f"{bill_id}_{safe_title}.pdf"
        
        if output_path.exists():
            print(f"  ✓ Cached: {output_path.name}")
            return output_path
        
        print(f"  > Downloading: {bill_id}")
        resp = requests.get(pdf_url)
        
        if resp.status_code == 200:
            output_path.write_bytes(resp.content)
            print(f"  ✓ Downloaded: {output_path.name}")
            return output_path
        else:
            print(f"  ✗ Failed to download")
            return None
    
    def scrape_topic(self, topic: str, congress: int = 118, limit: int = 20):
        """Scrape bills on a specific topic"""
        
        print(f"\n{'='*70}")
        print(f"Scraping Congressional Bills: {topic}")
        print(f"Congress: {congress} (Current)")
        print(f"{'='*70}\n")
        
        bills = self.search_bills(topic, congress, limit)
        
        downloaded = []
        
        for i, bill in enumerate(bills[:limit], 1):
            bill_type = bill.get('type', '').lower()
            bill_number = bill.get('number')
            title = bill.get('title', 'Untitled')
            
            bill_id = f"{congress}-{bill_type}{bill_number}"
            
            print(f"\n[{i}/{len(bills)}] {bill_type.upper()} {bill_number}")
            print(f"    {title[:100]}...")
            print(f"    Introduced: {bill.get('introducedDate', 'Unknown')}")
            
            # Get bill text URL
            text_url = self.get_bill_text(congress, bill_type, bill_number)
            
            if text_url:
                pdf_path = self.download_bill_pdf(text_url, bill_id, title)
                if pdf_path:
                    downloaded.append(pdf_path)
            else:
                print(f"  ✗ Text not available yet")
        
        print(f"\n{'='*70}")
        print(f"Downloaded {len(downloaded)} bills")
        print(f"{'='*70}")
        
        return downloaded


# Bill types
BILL_TYPES = {
    'hr': 'House Bill',
    's': 'Senate Bill',
    'hjres': 'House Joint Resolution',
    'sjres': 'Senate Joint Resolution',
    'hconres': 'House Concurrent Resolution',
    'sconres': 'Senate Concurrent Resolution',
    'hres': 'House Simple Resolution',
    'sres': 'Senate Simple Resolution',
}

# Example topics
EXAMPLE_TOPICS = [
    'artificial intelligence',
    'climate change',
    'healthcare reform',
    'tax reform',
    'education funding',
    'infrastructure',
    'cybersecurity',
    'privacy rights',
    'antitrust',
    'immigration',
]

# Example queries
EXAMPLE_QUERIES = [
    "What bills address AI regulation?",
    "How is Congress approaching data privacy?",
    "What healthcare reforms are being proposed?",
    "Bills related to renewable energy subsidies",
    "Cryptocurrency regulation proposals",
    "Infrastructure funding priorities",
]


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Congressional Bills Scraper")
        print("\nRequires Congress.gov API key:")
        print("  1. Sign up at: https://api.congress.gov/sign-up/")
        print("  2. Set: export CONGRESS_API_KEY='your-key'")
        print("\nUsage:")
        print("  python congress_bills.py <topic> [congress] [limit]")
        print("\nExamples:")
        print('  python congress_bills.py "artificial intelligence" 118 20')
        print('  python congress_bills.py "healthcare" 118 30')
        print('  python congress_bills.py "climate" 117 15')
        print("\nCurrent Congress: 118 (2023-2025)")
        print("\nExample topics:")
        for topic in EXAMPLE_TOPICS:
            print(f"  - {topic}")
        sys.exit(1)
    
    try:
        scraper = CongressScraper()
    except ValueError as e:
        print(f"Error: {e}")
        print("\nGet API key at: https://api.congress.gov/sign-up/")
        print("Then set: export CONGRESS_API_KEY='your-key'")
        sys.exit(1)
    
    topic = sys.argv[1]
    congress = int(sys.argv[2]) if len(sys.argv) > 2 else 118
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    
    files = scraper.scrape_topic(topic, congress, limit)
    
    if files:
        print("\n" + "="*70)
        print("To index these documents:")
        print("="*70)
        files_str = ' '.join(str(f) for f in files)
        print(f'cargo run -- add {files_str} --collection congress-bills')
        print("\nExample searches:")
        for query in EXAMPLE_QUERIES[:3]:
            print(f'  cargo run -- search "{query}" --collection congress-bills')

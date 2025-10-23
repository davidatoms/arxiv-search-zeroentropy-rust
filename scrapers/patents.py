#!/usr/bin/env python3
"""
USPTO Patents Scraper
Search and download patents using USPTO API
API: https://developer.uspto.gov/api-catalog
"""

import requests
from pathlib import Path
from typing import List, Dict, Optional
import time

class PatentsScraper:
    def __init__(self, cache_dir: str = "./patents_cache"):
        self.base_url = "https://developer.uspto.gov/ibd-api/v1"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def search_patents(self, query: str, limit: int = 20) -> List[Dict]:
        """Search patents by keyword"""
        # USPTO API has rate limits - using simpler approach
        # For production, consider using Google Patents API or PatentsView
        
        url = f"{self.base_url}/application/grants"
        
        params = {
            'searchText': query,
            'start': 0,
            'rows': min(limit, 100)
        }
        
        print(f"Searching patents for: {query}")
        
        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            results = data.get('response', {}).get('docs', [])[:limit]
            print(f"Found {len(results)} patents")
            return results
        except Exception as e:
            print(f"USPTO API error: {e}")
            print("Note: USPTO API may have rate limits or require authentication")
            print("Consider using Google Patents as alternative")
            return []
    
    def download_patent_pdf(self, patent_number: str, title: str) -> Optional[Path]:
        """Download patent PDF from USPTO"""
        # Clean patent number
        clean_number = patent_number.replace(',', '').replace(' ', '')
        
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:100]
        output_path = self.cache_dir / f"US{clean_number}_{safe_title}.pdf"
        
        if output_path.exists():
            print(f"  ✓ Cached: {output_path.name}")
            return output_path
        
        # USPTO PDF URL format
        pdf_url = f"https://pdfpiw.uspto.gov/.piw?Docid={clean_number}&homeurl=http%3A%2F%2Fpatft.uspto.gov%2Fnetacgi%2Fnph-Parser%3FSect1%3DPTO1%2526Sect2%3DHITOFF%2526d%3DPALL%2526p%3D1%2526u%3D%25252Fnetahtml%25252FPTO%25252Fsrchnum.htm%2526r%3D1%2526f%3DG%2526l%3D50%2526s1%3D{clean_number}.PN.%2526OS%3DPN%2F{clean_number}%2526RS%3DPN%2F{clean_number}&PageNum=&Rtype=&SectionNum=&idkey=NONE&Input=View+first+page"
        
        print(f"  > Downloading patent US{clean_number}...")
        
        try:
            resp = requests.get(pdf_url, timeout=30)
            if resp.status_code == 200 and len(resp.content) > 1000:
                output_path.write_bytes(resp.content)
                print(f"  ✓ Downloaded: {output_path.name}")
                return output_path
            else:
                print(f"  ✗ PDF not available")
                return None
        except Exception as e:
            print(f"  ✗ Download failed: {e}")
            return None
    
    def scrape_topic(self, topic: str, limit: int = 20):
        """Scrape patents on a specific topic"""
        
        print(f"\n{'='*70}")
        print(f"Scraping Patents: {topic}")
        print(f"{'='*70}\n")
        
        results = self.search_patents(topic, limit)
        
        downloaded = []
        
        for i, patent in enumerate(results[:limit], 1):
            patent_number = patent.get('patentNumber', patent.get('documentId', 'Unknown'))
            title = patent.get('title', patent.get('inventionTitle', 'Untitled'))
            date = patent.get('grantDate', patent.get('filingDate', 'Unknown date'))
            
            print(f"\n[{i}/{len(results)}] US Patent {patent_number}")
            print(f"    {title[:100]}...")
            print(f"    Date: {date}")
            
            pdf_path = self.download_patent_pdf(patent_number, title)
            if pdf_path:
                downloaded.append(pdf_path)
            
            time.sleep(1)  # Rate limiting
        
        print(f"\n{'='*70}")
        print(f"Downloaded {len(downloaded)} patents")
        print(f"{'='*70}")
        
        return downloaded


EXAMPLE_TOPICS = [
    'artificial intelligence',
    'machine learning algorithm',
    'neural network',
    'blockchain',
    'quantum computing',
    'renewable energy',
    'battery technology',
    'gene editing',
    'drug delivery',
    'autonomous vehicle',
]

EXAMPLE_QUERIES = [
    "What patents exist for transformer neural networks?",
    "Recent innovations in battery chemistry",
    "Patents related to CRISPR gene editing",
    "Blockchain consensus mechanisms",
    "Autonomous driving perception systems",
]


if __name__ == "__main__":
    import sys
    
    scraper = PatentsScraper()
    
    if len(sys.argv) < 2:
        print("USPTO Patents Scraper")
        print("\nNote: USPTO API has rate limits. For heavy usage, consider:")
        print("  - Google Patents Public Datasets")
        print("  - PatentsView API (https://patentsview.org/)")
        print("\nUsage:")
        print("  python patents.py <topic> [limit]")
        print("\nExamples:")
        print('  python patents.py "artificial intelligence" 20')
        print('  python patents.py "battery technology" 15')
        print('  python patents.py "gene editing" 10')
        print("\nExample topics:")
        for topic in EXAMPLE_TOPICS:
            print(f"  - {topic}")
        sys.exit(1)
    
    topic = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    
    files = scraper.scrape_topic(topic, limit)
    
    if files:
        print("\n" + "="*70)
        print("To index these documents:")
        print("="*70)
        files_str = ' '.join(str(f) for f in files)
        print(f'cargo run -- add {files_str} --collection patents')
        print("\nExample searches:")
        for query in EXAMPLE_QUERIES[:3]:
            print(f'  cargo run -- search "{query}" --collection patents')

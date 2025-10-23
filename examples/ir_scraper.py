#!/usr/bin/env python3
"""
Investor Relations Scraper
Downloads and indexes SEC filings, earnings transcripts, and IR documents
"""

import requests
import json
import time
from pathlib import Path
from datetime import datetime
import subprocess

class IRScraper:
    def __init__(self):
        self.sec_base = "https://data.sec.gov"
        self.headers = {
            'User-Agent': 'Research Bot research@example.com'  # SEC requires identification
        }
        self.cache_dir = Path("./ir_cache")
        self.cache_dir.mkdir(exist_ok=True)
        
    def get_company_filings(self, ticker: str, cik: str):
        """Get recent filings for a company"""
        url = f"{self.sec_base}/submissions/CIK{cik.zfill(10)}.json"
        
        resp = requests.get(url, headers=self.headers)
        resp.raise_for_status()
        
        data = resp.json()
        filings = data['filings']['recent']
        
        # Filter for key filing types
        key_types = ['10-K', '10-Q', '8-K', 'DEF 14A']  # Annual, Quarterly, Current, Proxy
        
        results = []
        for i, form_type in enumerate(filings['form']):
            if form_type in key_types:
                results.append({
                    'type': form_type,
                    'date': filings['filingDate'][i],
                    'accession': filings['accessionNumber'][i],
                    'description': filings.get('primaryDocument', [''])[i]
                })
        
        return results[:10]  # Last 10 key filings
    
    def download_filing(self, ticker: str, accession: str, filename: str):
        """Download a specific filing"""
        # Remove dashes from accession number for URL
        acc_no_dash = accession.replace('-', '')
        
        url = f"{self.sec_base}/Archives/edgar/data/{ticker}/{acc_no_dash}/{filename}"
        
        output_path = self.cache_dir / f"{ticker}_{accession}_{filename}"
        
        if output_path.exists():
            print(f"  ✓ Cached: {output_path.name}")
            return output_path
        
        print(f"  > Downloading: {filename}")
        resp = requests.get(url, headers=self.headers)
        
        if resp.status_code == 200:
            output_path.write_bytes(resp.content)
            print(f"  ✓ Downloaded: {output_path.name}")
            return output_path
        else:
            print(f"  ✗ Failed: {resp.status_code}")
            return None
    
    def index_documents(self, collection: str = "investor-relations"):
        """Index all downloaded documents into ZeroEntropy"""
        pdf_files = list(self.cache_dir.glob("*.pdf"))
        html_files = list(self.cache_dir.glob("*.htm"))
        
        print(f"\nIndexing {len(pdf_files)} PDFs and {len(html_files)} HTML files...")
        
        if pdf_files:
            # Index PDFs directly
            files_str = ' '.join(str(f) for f in pdf_files)
            cmd = f"cargo run -- add {files_str} --collection {collection}"
            subprocess.run(cmd, shell=True)
        
        if html_files:
            # Convert HTML to PDF first (requires wkhtmltopdf or similar)
            print("Note: HTML files need conversion to PDF for indexing")
            # TODO: Implement HTML -> PDF conversion
        
    def scrape_company(self, ticker: str, cik: str):
        """Full scrape workflow for one company"""
        print(f"\n{'='*60}")
        print(f"Scraping {ticker} (CIK: {cik})")
        print(f"{'='*60}")
        
        filings = self.get_company_filings(ticker, cik)
        print(f"\nFound {len(filings)} recent key filings")
        
        for filing in filings[:5]:  # Download last 5
            print(f"\n{filing['type']} - {filing['date']}")
            # Note: Actual download requires parsing the filing to get document name
            # This is simplified for illustration
            time.sleep(0.5)  # Rate limiting - be nice to SEC servers
        
        return filings


# Example usage and common queries
EXAMPLE_USAGE = """
# 1. Setup
scraper = IRScraper()

# 2. Scrape companies (CIK numbers from SEC EDGAR)
companies = {
    'AAPL': '0000320193',  # Apple
    'MSFT': '0000789019',  # Microsoft
    'GOOGL': '0001652044', # Alphabet
    'TSLA': '0001318605',  # Tesla
}

for ticker, cik in companies.items():
    scraper.scrape_company(ticker, cik)
    
# 3. Index documents
scraper.index_documents(collection='tech-ir')

# 4. Search across all companies
cargo run -- search "AI infrastructure investment plans" --collection tech-ir
cargo run -- search "regulatory risks mentioned in risk factors"
cargo run -- search "management discussion of margin pressure"
cargo run -- search "guidance for next quarter revenue"
"""


# Useful SEC CIK Lookup
COMMON_COMPANIES = {
    'Tech Giants': {
        'AAPL': '0000320193',
        'MSFT': '0000789019',
        'GOOGL': '0001652044',
        'META': '0001326801',
        'AMZN': '0001018724',
        'NVDA': '0001045810',
    },
    'Finance': {
        'JPM': '0000019617',
        'BAC': '0000070858',
        'GS': '0000886982',
        'MS': '0000895421',
    },
    'Auto': {
        'TSLA': '0001318605',
        'F': '0000037996',
        'GM': '0001467858',
    }
}


# Example ZeroEntropy Queries After Indexing
EXAMPLE_QUERIES = [
    # Strategic
    "What are the company's plans for international expansion?",
    "How is management thinking about capital allocation?",
    "What emerging technologies are mentioned in R&D discussion?",
    
    # Financial
    "Revenue breakdown by segment and geography",
    "Commentary on gross margin trends",
    "Guidance for operating expenses",
    
    # Risks
    "Supply chain disruption mentions",
    "Regulatory compliance concerns",
    "Competition and market share discussion",
    
    # M&A
    "Recent acquisitions and integration status",
    "Divestiture plans or asset sales",
    
    # Comparative
    "How do different companies describe AI strategy?",
    "Which companies mention climate risk most?",
]


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python ir_scraper.py <ticker> <cik>")
        print("\nExample: python ir_scraper.py AAPL 0000320193")
        print("\nCommon CIKs:")
        for category, companies in COMMON_COMPANIES.items():
            print(f"\n{category}:")
            for ticker, cik in companies.items():
                print(f"  {ticker}: {cik}")
        print("\nFind CIK at: https://www.sec.gov/edgar/searchedgar/companysearch.html")
        sys.exit(1)
    
    ticker = sys.argv[1]
    cik = sys.argv[2]
    
    scraper = IRScraper()
    scraper.scrape_company(ticker, cik)
    scraper.index_documents()
    
    print("\n" + "="*60)
    print("Example queries to try:")
    print("="*60)
    for query in EXAMPLE_QUERIES[:5]:
        print(f'  cargo run -- search "{query}" --collection investor-relations')

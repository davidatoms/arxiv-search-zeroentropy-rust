#!/usr/bin/env python3
"""
Federal Register Scraper
Download and index federal regulations, rules, and notices
API: https://www.federalregister.gov/developers/documentation/api/v1
"""

import requests
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class FederalRegisterScraper:
    def __init__(self, cache_dir: str = "./fed_register_cache"):
        self.base_url = "https://www.federalregister.gov/api/v1"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def search_documents(self, 
                        query: Optional[str] = None,
                        agencies: Optional[List[str]] = None,
                        doc_types: Optional[List[str]] = None,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        per_page: int = 100) -> List[Dict]:
        """
        Search Federal Register documents
        
        Args:
            query: Search term (optional)
            agencies: List of agency slugs (e.g., ['epa', 'fda', 'sec'])
            doc_types: ['RULE', 'PRORULE', 'NOTICE', 'PRESDOCU']
            start_date: YYYY-MM-DD
            end_date: YYYY-MM-DD
            per_page: Results per page (max 1000)
        """
        url = f"{self.base_url}/documents.json"
        
        params = {
            'per_page': per_page,
            'order': 'newest'
        }
        
        if query:
            params['conditions[term]'] = query
        if agencies:
            params['conditions[agencies][]'] = agencies
        if doc_types:
            params['conditions[type][]'] = doc_types
        if start_date:
            params['conditions[publication_date][gte]'] = start_date
        if end_date:
            params['conditions[publication_date][lte]'] = end_date
            
        print(f"Searching Federal Register...")
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        data = resp.json()
        results = data.get('results', [])
        
        print(f"Found {len(results)} documents (total: {data.get('count', 0)})")
        return results
    
    def get_document_details(self, document_number: str) -> Dict:
        """Get full document details including text"""
        url = f"{self.base_url}/documents/{document_number}.json"
        
        resp = requests.get(url)
        resp.raise_for_status()
        
        return resp.json()
    
    def download_pdf(self, document_number: str, title: str) -> Optional[Path]:
        """Download PDF version of document"""
        pdf_url = f"https://www.federalregister.gov/documents/full_text/pdf/{document_number}.pdf"
        
        # Sanitize filename
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:100]
        output_path = self.cache_dir / f"{document_number}_{safe_title}.pdf"
        
        if output_path.exists():
            print(f"  ✓ Cached: {output_path.name}")
            return output_path
        
        print(f"  > Downloading PDF: {document_number}")
        resp = requests.get(pdf_url)
        
        if resp.status_code == 200:
            output_path.write_bytes(resp.content)
            print(f"  ✓ Downloaded: {output_path.name}")
            return output_path
        else:
            print(f"  ✗ PDF not available")
            return None
    
    def save_text(self, document_number: str, title: str, full_text: str) -> Path:
        """Save full text as markdown file"""
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:100]
        output_path = self.cache_dir / f"{document_number}_{safe_title}.md"
        
        output_path.write_text(full_text, encoding='utf-8')
        return output_path
    
    def scrape_topic(self, 
                     topic: str,
                     agencies: Optional[List[str]] = None,
                     days_back: int = 30,
                     limit: int = 50):
        """Scrape documents on a specific topic"""
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        print(f"\n{'='*70}")
        print(f"Scraping Federal Register: {topic}")
        print(f"Date range: {start_date.date()} to {end_date.date()}")
        if agencies:
            print(f"Agencies: {', '.join(agencies)}")
        print(f"{'='*70}\n")
        
        results = self.search_documents(
            query=topic,
            agencies=agencies,
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d'),
            per_page=limit
        )
        
        downloaded = []
        
        for i, doc in enumerate(results[:limit], 1):
            print(f"\n[{i}/{min(limit, len(results))}] {doc['type']}: {doc['title'][:80]}...")
            print(f"    Agency: {', '.join(doc.get('agencies', [{'name': 'Unknown'}])[0].get('name', 'Unknown'))}")
            print(f"    Date: {doc['publication_date']}")
            print(f"    Document #: {doc['document_number']}")
            
            # Download PDF if available
            pdf_path = self.download_pdf(doc['document_number'], doc['title'])
            if pdf_path:
                downloaded.append(pdf_path)
            else:
                # Fallback: get full text and save as markdown
                details = self.get_document_details(doc['document_number'])
                if 'body_html_url' in details or 'full_text_xml_url' in details:
                    # For now, save JSON metadata
                    json_path = self.cache_dir / f"{doc['document_number']}_metadata.json"
                    json_path.write_text(json.dumps(details, indent=2))
                    print(f"  ✓ Saved metadata")
        
        print(f"\n{'='*70}")
        print(f"Downloaded {len(downloaded)} documents")
        print(f"{'='*70}")
        
        return downloaded


# Useful agency slugs
AGENCIES = {
    'EPA': 'environmental-protection-agency',
    'FDA': 'food-and-drug-administration',
    'SEC': 'securities-and-exchange-commission',
    'FCC': 'federal-communications-commission',
    'DOT': 'department-of-transportation',
    'DOE': 'department-of-energy',
    'HHS': 'department-of-health-and-human-services',
    'DOL': 'department-of-labor',
    'OSHA': 'occupational-safety-and-health-administration',
    'FTC': 'federal-trade-commission',
    'CFPB': 'consumer-financial-protection-bureau',
}

# Example topics to scrape
EXAMPLE_TOPICS = {
    'AI/Tech': [
        'artificial intelligence',
        'algorithmic trading',
        'data privacy',
        'cybersecurity',
        'cryptocurrency',
    ],
    'Environment': [
        'climate change',
        'emissions standards',
        'renewable energy',
        'endangered species',
        'water quality',
    ],
    'Finance': [
        'securities regulation',
        'banking rules',
        'consumer protection',
        'cryptocurrency regulation',
    ],
    'Healthcare': [
        'drug approval',
        'medical device',
        'healthcare privacy',
        'medicare reimbursement',
    ],
}

# Example queries after indexing
EXAMPLE_QUERIES = [
    "What new AI regulations have been proposed?",
    "How is the FDA regulating medical AI devices?",
    "What are the latest emissions standards for vehicles?",
    "SEC guidance on cryptocurrency disclosure",
    "Changes to drug approval pathways",
    "New cybersecurity requirements for financial institutions",
]


if __name__ == "__main__":
    import sys
    
    scraper = FederalRegisterScraper()
    
    if len(sys.argv) < 2:
        print("Federal Register Scraper")
        print("\nUsage:")
        print("  python federal_register.py <topic> [agency] [days_back] [limit]")
        print("\nExamples:")
        print('  python federal_register.py "artificial intelligence" 30 20')
        print('  python federal_register.py "emissions" epa 60 30')
        print('  python federal_register.py "drug approval" fda 90 50')
        print("\nCommon agencies:", ', '.join(AGENCIES.keys()))
        print("\nExample topics:")
        for category, topics in EXAMPLE_TOPICS.items():
            print(f"\n{category}:")
            for topic in topics:
                print(f"  - {topic}")
        sys.exit(1)
    
    topic = sys.argv[1]
    agency = sys.argv[2] if len(sys.argv) > 2 else None
    days_back = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 50
    
    agencies = [AGENCIES.get(agency.upper(), agency)] if agency else None
    
    files = scraper.scrape_topic(topic, agencies, days_back, limit)
    
    if files:
        print("\n" + "="*70)
        print("To index these documents:")
        print("="*70)
        files_str = ' '.join(str(f) for f in files)
        print(f'cargo run -- add {files_str} --collection federal-register')
        print("\nExample searches:")
        for query in EXAMPLE_QUERIES[:3]:
            print(f'  cargo run -- search "{query}" --collection federal-register')

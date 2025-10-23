#!/usr/bin/env python3
"""
Court Opinions Scraper
Download and index case law from CourtListener
API: https://www.courtlistener.com/api/rest-info/
Free API, no key required
"""

import requests
import time
from pathlib import Path
from typing import List, Dict, Optional

class CourtOpinionsScraper:
    def __init__(self, cache_dir: str = "./court_opinions_cache"):
        self.base_url = "https://www.courtlistener.com/api/rest/v3"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def search_opinions(self,
                       query: str,
                       court: Optional[str] = None,
                       after_date: Optional[str] = None,
                       before_date: Optional[str] = None,
                       limit: int = 20) -> List[Dict]:
        """
        Search court opinions
        
        Args:
            query: Search terms
            court: Court identifier (e.g., 'scotus', 'ca9', 'nysd')
            after_date: YYYY-MM-DD
            before_date: YYYY-MM-DD
            limit: Number of results
        """
        url = f"{self.base_url}/search/"
        
        params = {
            'q': query,
            'type': 'o',  # opinions
            'order_by': 'score desc',
        }
        
        if court:
            params['court'] = court
        if after_date:
            params['filed_after'] = after_date
        if before_date:
            params['filed_before'] = before_date
            
        print(f"Searching court opinions for: {query}")
        if court:
            print(f"  Court: {court}")
        
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        data = resp.json()
        results = data.get('results', [])[:limit]
        
        print(f"Found {len(results)} opinions")
        return results
    
    def get_opinion_details(self, opinion_id: int) -> Dict:
        """Get detailed opinion information"""
        url = f"{self.base_url}/opinions/{opinion_id}/"
        
        resp = requests.get(url)
        resp.raise_for_status()
        
        return resp.json()
    
    def download_opinion_pdf(self, pdf_url: str, case_name: str, citation: str) -> Optional[Path]:
        """Download opinion PDF"""
        safe_name = "".join(c for c in case_name if c.isalnum() or c in (' ', '-', '_'))[:80]
        safe_cite = "".join(c for c in citation if c.isalnum() or c in (' ', '-', '_'))[:30]
        
        output_path = self.cache_dir / f"{safe_cite}_{safe_name}.pdf"
        
        if output_path.exists():
            print(f"  ✓ Cached: {output_path.name}")
            return output_path
        
        print(f"  > Downloading PDF...")
        
        # CourtListener requires full URL
        if not pdf_url.startswith('http'):
            pdf_url = f"https://www.courtlistener.com{pdf_url}"
        
        resp = requests.get(pdf_url, allow_redirects=True)
        
        if resp.status_code == 200 and resp.headers.get('content-type') == 'application/pdf':
            output_path.write_bytes(resp.content)
            print(f"  ✓ Downloaded: {output_path.name}")
            return output_path
        else:
            print(f"  ✗ PDF not available")
            return None
    
    def save_opinion_text(self, case_name: str, citation: str, text: str) -> Path:
        """Save opinion text as markdown"""
        safe_name = "".join(c for c in case_name if c.isalnum() or c in (' ', '-', '_'))[:80]
        safe_cite = "".join(c for c in citation if c.isalnum() or c in (' ', '-', '_'))[:30]
        
        output_path = self.cache_dir / f"{safe_cite}_{safe_name}.md"
        
        content = f"# {case_name}\n\n**Citation:** {citation}\n\n---\n\n{text}"
        output_path.write_text(content, encoding='utf-8')
        
        return output_path
    
    def scrape_topic(self, 
                     topic: str,
                     court: Optional[str] = None,
                     years_back: int = 5,
                     limit: int = 20):
        """Scrape opinions on a specific topic"""
        
        from datetime import datetime, timedelta
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years_back*365)
        
        print(f"\n{'='*70}")
        print(f"Scraping Court Opinions: {topic}")
        if court:
            print(f"Court: {COURTS.get(court, court)}")
        print(f"Date range: {start_date.date()} to {end_date.date()}")
        print(f"{'='*70}\n")
        
        results = self.search_opinions(
            query=topic,
            court=court,
            after_date=start_date.strftime('%Y-%m-%d'),
            before_date=end_date.strftime('%Y-%m-%d'),
            limit=limit
        )
        
        downloaded = []
        
        for i, result in enumerate(results, 1):
            case_name = result.get('caseName', 'Unknown Case')
            citation = result.get('citation', ['No citation'])[0] if result.get('citation') else 'No citation'
            court_name = result.get('court', 'Unknown Court')
            date_filed = result.get('dateFiled', 'Unknown date')
            
            print(f"\n[{i}/{len(results)}] {case_name}")
            print(f"    Citation: {citation}")
            print(f"    Court: {court_name}")
            print(f"    Filed: {date_filed}")
            
            # Try to download PDF
            if 'download_url' in result or 'local_path' in result:
                pdf_url = result.get('download_url') or result.get('local_path')
                pdf_path = self.download_opinion_pdf(pdf_url, case_name, citation)
                if pdf_path:
                    downloaded.append(pdf_path)
            
            # Fallback: save text if available
            if 'snippet' in result:
                text = result['snippet']
                text_path = self.save_opinion_text(case_name, citation, text)
                if text_path not in downloaded:
                    downloaded.append(text_path)
                    print(f"  ✓ Saved text snippet")
            
            time.sleep(0.5)  # Rate limiting
        
        print(f"\n{'='*70}")
        print(f"Downloaded {len(downloaded)} documents")
        print(f"{'='*70}")
        
        return downloaded


# Common court identifiers
COURTS = {
    # Supreme Court
    'scotus': 'Supreme Court of the United States',
    
    # Federal Appeals Courts
    'ca1': '1st Circuit Court of Appeals',
    'ca2': '2nd Circuit Court of Appeals',
    'ca3': '3rd Circuit Court of Appeals',
    'ca4': '4th Circuit Court of Appeals',
    'ca5': '5th Circuit Court of Appeals',
    'ca6': '6th Circuit Court of Appeals',
    'ca7': '7th Circuit Court of Appeals',
    'ca8': '8th Circuit Court of Appeals',
    'ca9': '9th Circuit Court of Appeals',
    'ca10': '10th Circuit Court of Appeals',
    'ca11': '11th Circuit Court of Appeals',
    'cadc': 'D.C. Circuit Court of Appeals',
    'cafc': 'Federal Circuit Court of Appeals',
    
    # Federal District Courts (examples)
    'nysd': 'S.D. New York',
    'nynd': 'N.D. New York',
    'cand': 'N.D. California',
    'cacd': 'C.D. California',
    'casd': 'S.D. California',
    'txnd': 'N.D. Texas',
    'dcd': 'D.C. District Court',
    
    # State Supreme Courts (examples)
    'cal': 'California Supreme Court',
    'ny': 'New York Court of Appeals',
    'tex': 'Texas Supreme Court',
    'fla': 'Florida Supreme Court',
}

# Example topics
EXAMPLE_TOPICS = {
    'Tech Law': [
        'software patent',
        'fair use digital',
        'privacy data breach',
        'antitrust technology',
        'API copyright',
    ],
    'Constitutional': [
        'first amendment',
        'fourth amendment search',
        'equal protection',
        'due process',
        'commerce clause',
    ],
    'Business': [
        'securities fraud',
        'breach of contract',
        'fiduciary duty',
        'antitrust',
        'trade secret',
    ],
    'Criminal': [
        'sentencing guidelines',
        'Miranda warning',
        'probable cause',
        'qualified immunity',
    ],
}

# Example queries
EXAMPLE_QUERIES = [
    "How have courts interpreted software patents?",
    "What is the current state of fair use for AI training?",
    "Supreme Court decisions on data privacy",
    "Circuit split on antitrust issues in tech",
    "Recent qualified immunity cases",
]


if __name__ == "__main__":
    import sys
    
    scraper = CourtOpinionsScraper()
    
    if len(sys.argv) < 2:
        print("Court Opinions Scraper")
        print("\nUsage:")
        print("  python court_opinions.py <topic> [court] [years_back] [limit]")
        print("\nExamples:")
        print('  python court_opinions.py "software patent" scotus 10 20')
        print('  python court_opinions.py "privacy" ca9 5 30')
        print('  python court_opinions.py "antitrust" 3 25')
        print("\nCommon courts:")
        for code, name in list(COURTS.items())[:10]:
            print(f"  {code:8} - {name}")
        print("  ... and more")
        print("\nExample topics:")
        for category, topics in EXAMPLE_TOPICS.items():
            print(f"\n{category}:")
            for topic in topics:
                print(f"  - {topic}")
        sys.exit(1)
    
    topic = sys.argv[1]
    court = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in COURTS else None
    years_back = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    
    files = scraper.scrape_topic(topic, court, years_back, limit)
    
    if files:
        print("\n" + "="*70)
        print("To index these documents:")
        print("="*70)
        files_str = ' '.join(str(f) for f in files)
        print(f'cargo run -- add {files_str} --collection court-opinions')
        print("\nExample searches:")
        for query in EXAMPLE_QUERIES[:3]:
            print(f'  cargo run -- search "{query}" --collection court-opinions')

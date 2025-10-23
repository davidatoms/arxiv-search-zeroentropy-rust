#!/usr/bin/env python3
"""
Clinical Trials Scraper
Search and download clinical trial data from ClinicalTrials.gov
API: https://clinicaltrials.gov/api/v2/
"""

import requests
import json
from pathlib import Path
from typing import List, Dict, Optional

class ClinicalTrialsScraper:
    def __init__(self, cache_dir: str = "./clinical_trials_cache"):
        self.base_url = "https://clinicaltrials.gov/api/v2"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def search_trials(self,
                      query: Optional[str] = None,
                      condition: Optional[str] = None,
                      intervention: Optional[str] = None,
                      status: Optional[List[str]] = None,
                      limit: int = 20) -> List[Dict]:
        """
        Search clinical trials
        
        Args:
            query: General search term
            condition: Disease or condition
            intervention: Treatment or intervention
            status: Trial status (e.g., ['RECRUITING', 'COMPLETED'])
            limit: Number of results
        """
        url = f"{self.base_url}/studies"
        
        params = {
            'format': 'json',
            'pageSize': min(limit, 100)
        }
        
        # Build query string
        query_parts = []
        if query:
            query_parts.append(query)
        if condition:
            query_parts.append(f"AREA[Condition]{condition}")
        if intervention:
            query_parts.append(f"AREA[Intervention]{intervention}")
        if status:
            for s in status:
                query_parts.append(f"AREA[OverallStatus]{s}")
        
        if query_parts:
            params['query.term'] = ' AND '.join(query_parts)
        
        print(f"Searching clinical trials...")
        if condition:
            print(f"  Condition: {condition}")
        if intervention:
            print(f"  Intervention: {intervention}")
        
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        data = resp.json()
        studies = data.get('studies', [])
        
        print(f"Found {len(studies)} trials")
        return studies
    
    def get_trial_details(self, nct_id: str) -> Dict:
        """Get detailed trial information"""
        url = f"{self.base_url}/studies/{nct_id}"
        
        params = {'format': 'json'}
        
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        
        return resp.json()
    
    def save_trial_data(self, nct_id: str, data: Dict) -> Path:
        """Save trial data as JSON and markdown"""
        # Save JSON
        json_path = self.cache_dir / f"{nct_id}_data.json"
        json_path.write_text(json.dumps(data, indent=2), encoding='utf-8')
        
        # Create markdown summary
        protocol = data.get('protocolSection', {})
        identification = protocol.get('identificationModule', {})
        description = protocol.get('descriptionModule', {})
        status = protocol.get('statusModule', {})
        design = protocol.get('designModule', {})
        
        title = identification.get('officialTitle', identification.get('briefTitle', 'Unknown'))
        brief_summary = description.get('briefSummary', 'No summary available')
        detailed_desc = description.get('detailedDescription', '')
        
        md_content = f"""# {title}

**NCT ID:** {nct_id}

**Status:** {status.get('overallStatus', 'Unknown')}

**Start Date:** {status.get('startDateStruct', {}).get('date', 'Unknown')}

**Completion Date:** {status.get('completionDateStruct', {}).get('date', 'Unknown')}

**Study Type:** {design.get('studyType', 'Unknown')}

## Brief Summary

{brief_summary}

## Detailed Description

{detailed_desc if detailed_desc else 'Not provided'}

## Conditions

{', '.join(protocol.get('conditionsModule', {}).get('conditions', []))}

## Interventions

"""
        interventions = protocol.get('armsInterventionsModule', {}).get('interventions', [])
        for interv in interventions:
            md_content += f"- {interv.get('type', 'Unknown')}: {interv.get('name', 'Unknown')}\n"
        
        md_path = self.cache_dir / f"{nct_id}_summary.md"
        md_path.write_text(md_content, encoding='utf-8')
        
        return md_path
    
    def scrape_topic(self,
                     condition: Optional[str] = None,
                     intervention: Optional[str] = None,
                     status: Optional[List[str]] = None,
                     limit: int = 20):
        """Scrape trials for a specific condition/intervention"""
        
        print(f"\n{'='*70}")
        print(f"Scraping Clinical Trials")
        if condition:
            print(f"Condition: {condition}")
        if intervention:
            print(f"Intervention: {intervention}")
        print(f"{'='*70}\n")
        
        studies = self.search_trials(
            condition=condition,
            intervention=intervention,
            status=status,
            limit=limit
        )
        
        saved = []
        
        for i, study in enumerate(studies[:limit], 1):
            protocol = study.get('protocolSection', {})
            identification = protocol.get('identificationModule', {})
            status_mod = protocol.get('statusModule', {})
            
            nct_id = identification.get('nctId', 'Unknown')
            title = identification.get('briefTitle', 'Unknown')
            overall_status = status_mod.get('overallStatus', 'Unknown')
            
            print(f"\n[{i}/{len(studies)}] {nct_id}")
            print(f"    {title[:100]}...")
            print(f"    Status: {overall_status}")
            
            # Save trial data
            md_path = self.save_trial_data(nct_id, study)
            saved.append(md_path)
            print(f"  ✓ Saved: {md_path.name}")
        
        print(f"\n{'='*70}")
        print(f"Saved {len(saved)} trial documents")
        print(f"{'='*70}")
        
        return saved


EXAMPLE_CONDITIONS = [
    'Alzheimer Disease',
    'Cancer',
    'Diabetes',
    'COVID-19',
    'Parkinson Disease',
    'Depression',
    'Heart Disease',
    'Arthritis',
    'Multiple Sclerosis',
    'Obesity',
]

EXAMPLE_INTERVENTIONS = [
    'Immunotherapy',
    'Gene Therapy',
    'mRNA vaccine',
    'Monoclonal Antibody',
    'CAR T-cell',
    'CRISPR',
    'Checkpoint Inhibitor',
]

TRIAL_STATUSES = [
    'NOT_YET_RECRUITING',
    'RECRUITING',
    'ENROLLING_BY_INVITATION',
    'ACTIVE_NOT_RECRUITING',
    'COMPLETED',
    'SUSPENDED',
    'TERMINATED',
    'WITHDRAWN',
]

EXAMPLE_QUERIES = [
    "What trials are testing mRNA vaccines for cancer?",
    "Recent CAR T-cell therapy trials for leukemia",
    "Gene therapy approaches for Alzheimer's disease",
    "COVID-19 treatment trials with monoclonal antibodies",
    "CRISPR trials for genetic diseases",
]


if __name__ == "__main__":
    import sys
    
    scraper = ClinicalTrialsScraper()
    
    if len(sys.argv) < 2:
        print("Clinical Trials Scraper")
        print("\nUsage:")
        print("  python clinical_trials.py <condition> [intervention] [limit]")
        print("\nExamples:")
        print('  python clinical_trials.py "cancer" "immunotherapy" 20')
        print('  python clinical_trials.py "Alzheimer" "gene therapy" 15')
        print('  python clinical_trials.py "diabetes" 30')
        print("\nCommon conditions:")
        for cond in EXAMPLE_CONDITIONS:
            print(f"  - {cond}")
        print("\nCommon interventions:")
        for interv in EXAMPLE_INTERVENTIONS:
            print(f"  - {interv}")
        print("\nTrial statuses:")
        for status in TRIAL_STATUSES[:4]:
            print(f"  - {status}")
        sys.exit(1)
    
    condition = sys.argv[1]
    intervention = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].isdigit() else None
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else (int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 20)
    
    # Search recruiting and completed trials
    status = ['RECRUITING', 'COMPLETED']
    
    files = scraper.scrape_topic(condition, intervention, status, limit)
    
    if files:
        print("\n" + "="*70)
        print("To index these documents:")
        print("="*70)
        files_str = ' '.join(str(f) for f in files)
        print(f'cargo run -- add {files_str} --collection clinical-trials')
        print("\nExample searches:")
        for query in EXAMPLE_QUERIES[:3]:
            print(f'  cargo run -- search "{query}" --collection clinical-trials')

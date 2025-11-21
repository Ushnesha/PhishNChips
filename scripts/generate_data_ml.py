#!/usr/bin/env python3
"""
PhishNChips ML Data Generator
Generates URLs WITHOUT risk scores - Elasticsearch ML calculates them
"""
import random
import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict
import time
import argparse

# URL patterns
SUSPICIOUS_DOMAINS = [
    'secure-login', 'account-verify', 'update-info', 'banking-secure',
    'paypal-security', 'apple-verify', 'amazon-update', 'microsoft-account'
]

SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz']
LEGITIMATE_TLDS = ['.com', '.org', '.net', '.edu']

LEGITIMATE_DOMAINS = [
    'google.com', 'github.com', 'amazon.com', 'microsoft.com'
]

REGIONS = ['US', 'EU', 'ASIA']


def generate_url() -> str:
    """Generate a URL (phishing or legitimate) - NO risk score"""
    if random.random() < 0.3:  # 30% phishing
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        protocol = 'http' if random.random() > 0.3 else 'https'
        return f"{protocol}://{domain}{tld}"
    else:  # 70% legitimate
        domain = random.choice(LEGITIMATE_DOMAINS)
        protocol = 'https'
        return f"{protocol}://{domain}"


def generate_report(region: str = None) -> Dict:
    """
    Generate a phishing report WITHOUT risk_score
    ML model will calculate it
    """
    if region is None:
        region = random.choice(REGIONS)
    
    url = generate_url()
    
    # Generate timestamp within last 7 days
    days_ago = random.uniform(0, 7)
    timestamp = datetime.utcnow() - timedelta(days=days_ago)
    
    # NO risk_score field - ML will add it!
    report = {
        'url': url,
        # 'risk_score': NOT INCLUDED - ML calculates this
        'region': region,
        'timestamp': timestamp.isoformat() + 'Z',
        'user_agent': random.choice([
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120.0.0.0'
        ]),
        'reported_by': 'data-generator-ml',
        'metadata': {
            'auto_detected': True,
            'ml_enabled': True
        }
    }
    
    return report


def send_report(report: Dict, api_url: str) -> Dict:
    """Send a report to the ML API and get back the ML-calculated risk_score"""
    try:
        response = requests.post(
            f"{api_url}/report",
            json=report,
            timeout=10
        )
        if response.status_code == 201:
            result = response.json()
            # ML API returns the calculated risk_score
            return {
                'success': True,
                'risk_score': result.get('risk_score', 0.0),
                'report_id': result.get('report_id')
            }
        return {'success': False, 'error': f'Status {response.status_code}'}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def generate_batch(count: int, region: str = None) -> List[Dict]:
    """Generate a batch of reports WITHOUT risk scores"""
    reports = []
    for _ in range(count):
        report = generate_report(region)
        reports.append(report)
    return reports


def save_to_file(reports: List[Dict], filename: str):
    """Save reports to a JSON file"""
    with open(filename, 'w') as f:
        json.dump(reports, f, indent=2)
    print(f"Saved {len(reports)} reports (without risk_scores) to {filename}")


def send_batch(reports: List[Dict], api_url: str, delay: float = 0):
    """Send batch to ML API and collect ML-calculated scores"""
    success_count = 0
    fail_count = 0
    risk_scores = []
    
    print(f"Sending {len(reports)} reports to ML API at {api_url}...")
    print("(ML will calculate risk_scores for each URL)")
    
    for i, report in enumerate(reports, 1):
        result = send_report(report, api_url)
        
        if result['success']:
            success_count += 1
            risk_scores.append(result['risk_score'])
            if i % 10 == 0:
                avg_score = sum(risk_scores) / len(risk_scores)
                print(f"Progress: {i}/{len(reports)} - Avg ML risk_score: {avg_score:.3f}")
        else:
            fail_count += 1
        
        if delay > 0:
            time.sleep(delay)
    
    # Statistics
    if risk_scores:
        high_risk = sum(1 for s in risk_scores if s >= 0.7)
        medium_risk = sum(1 for s in risk_scores if 0.4 <= s < 0.7)
        low_risk = sum(1 for s in risk_scores if s < 0.4)
        
        print(f"\n{'='*60}")
        print(f"Completed: {success_count} successful, {fail_count} failed")
        print(f"\nML Risk Score Distribution:")
        print(f"  High Risk (≥0.7):     {high_risk} ({high_risk/len(risk_scores)*100:.1f}%)")
        print(f"  Medium Risk (0.4-0.7): {medium_risk} ({medium_risk/len(risk_scores)*100:.1f}%)")
        print(f"  Low Risk (<0.4):      {low_risk} ({low_risk/len(risk_scores)*100:.1f}%)")
        print(f"  Average Risk Score:   {sum(risk_scores)/len(risk_scores):.3f}")
        print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description='Generate data for ML-powered PhishNChips')
    parser.add_argument('--count', type=int, default=100, help='Number of reports to generate')
    parser.add_argument('--region', choices=['US', 'EU', 'ASIA'], help='Specific region')
    parser.add_argument('--output', type=str, help='Output JSON file')
    parser.add_argument('--send', action='store_true', help='Send to ML API')
    parser.add_argument('--api-url', type=str, default='http://localhost:8000', help='API endpoint')
    parser.add_argument('--delay', type=float, default=0, help='Delay between requests')
    parser.add_argument('--balanced', action='store_true', help='Balanced across regions')
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print(f"PhishNChips ML Data Generator")
    print(f"{'='*60}")
    print(f"Generating {args.count} URLs (NO risk_scores)")
    print(f"ML model in Elasticsearch will calculate risk_scores")
    print(f"{'='*60}\n")
    
    if args.balanced:
        reports_per_region = args.count // len(REGIONS)
        reports = []
        for region in REGIONS:
            print(f"Generating {reports_per_region} URLs for {region}...")
            reports.extend(generate_batch(reports_per_region, region))
        remaining = args.count - len(reports)
        if remaining > 0:
            reports.extend(generate_batch(remaining))
    else:
        reports = generate_batch(args.count, args.region)
    
    print(f"Generated {len(reports)} reports (without risk_scores)\n")
    
    # Save to file if requested
    if args.output:
        save_to_file(reports, args.output)
    
    # Send to ML API if requested
    if args.send:
        send_batch(reports, args.api_url, args.delay)


if __name__ == '__main__':
    main()


#!/usr/bin/env python3
"""
PhishNChips Data Generator
Generates synthetic phishing data for testing and evaluation
"""
import random
import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict
import time
import argparse


# Phishing URL patterns and components
SUSPICIOUS_DOMAINS = [
    'secure-login', 'account-verify', 'update-info', 'confirm-details',
    'banking-secure', 'paypal-security', 'apple-verify', 'amazon-update',
    'microsoft-account', 'google-security', 'facebook-login', 'netflix-payment'
]

SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', '.date', '.loan']
LEGITIMATE_TLDS = ['.com', '.org', '.net', '.edu', '.gov']

SUSPICIOUS_KEYWORDS = [
    'login', 'signin', 'verify', 'account', 'suspended', 'confirm',
    'update', 'secure', 'banking', 'password-reset', 'urgent', 'alert',
    'validation', 'authenticate', 'credentials', 'security-check'
]

IP_ADDRESSES = [
    '192.168.1.100', '10.0.0.50', '172.16.0.1', '203.0.113.0',
    '198.51.100.0', '93.184.216.34', '151.101.1.140'
]

REGIONS = ['US', 'EU', 'ASIA']

LEGITIMATE_DOMAINS = [
    'google.com', 'github.com', 'stackoverflow.com', 'amazon.com',
    'microsoft.com', 'apple.com', 'wikipedia.org', 'reddit.com',
    'twitter.com', 'linkedin.com', 'youtube.com', 'facebook.com'
]


def generate_phishing_url() -> tuple:
    """Generate a suspicious phishing URL with high risk score"""
    risk_score = random.uniform(0.7, 1.0)
    
    url_type = random.choice(['domain', 'ip', 'subdomain', 'keyword'])
    
    if url_type == 'ip':
        # IP-based URL (very suspicious)
        ip = random.choice(IP_ADDRESSES)
        path = f"/{random.choice(SUSPICIOUS_KEYWORDS)}"
        url = f"http://{ip}{path}"
        risk_score = max(risk_score, 0.85)
        
    elif url_type == 'subdomain':
        # Excessive subdomains
        subdomains = '.'.join([random.choice(SUSPICIOUS_DOMAINS) for _ in range(random.randint(3, 5))])
        tld = random.choice(SUSPICIOUS_TLDS)
        url = f"http://{subdomains}{tld}"
        risk_score = max(risk_score, 0.75)
        
    elif url_type == 'keyword':
        # Suspicious keywords with legitimate-looking domain
        domain = random.choice(SUSPICIOUS_DOMAINS)
        keyword = random.choice(SUSPICIOUS_KEYWORDS)
        tld = random.choice(SUSPICIOUS_TLDS + LEGITIMATE_TLDS)
        protocol = 'http' if random.random() > 0.3 else 'https'
        url = f"{protocol}://{domain}{tld}/{keyword}"
        risk_score = max(risk_score, 0.70)
        
    else:
        # General suspicious domain
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        protocol = 'http' if random.random() > 0.4 else 'https'
        url = f"{protocol}://{domain}{tld}"
        risk_score = max(risk_score, 0.70)
    
    return url, round(risk_score, 3)


def generate_legitimate_url() -> tuple:
    """Generate a legitimate URL with low risk score"""
    domain = random.choice(LEGITIMATE_DOMAINS)
    protocol = 'https' if random.random() > 0.1 else 'http'
    
    paths = ['', '/about', '/products', '/services', '/contact', '/blog', '/docs']
    path = random.choice(paths)
    
    url = f"{protocol}://{domain}{path}"
    risk_score = round(random.uniform(0.0, 0.3), 3)
    
    return url, risk_score


def generate_moderate_url() -> tuple:
    """Generate a URL with moderate risk score"""
    domain = f"{random.choice(['my', 'user', 'account', 'app'])}-{random.choice(LEGITIMATE_DOMAINS)}"
    tld = random.choice(LEGITIMATE_TLDS)
    protocol = 'http' if random.random() > 0.5 else 'https'
    
    url = f"{protocol}://{domain}"
    risk_score = round(random.uniform(0.4, 0.6), 3)
    
    return url, risk_score


def generate_report(region: str = None, include_risk_score: bool = False, use_ml_model: bool = False) -> Dict:
    """Generate a single phishing report
    
    Args:
        region: Target region (US, EU, ASIA)
        include_risk_score: If False, API will calculate risk_score
        use_ml_model: If True, API will use ML model; if False, uses rule-based
    """
    if region is None:
        region = random.choice(REGIONS)
    
    # Determine URL type based on distribution
    url_category = random.choices(
        ['phishing', 'legitimate', 'moderate'],
        weights=[0.3, 0.5, 0.2],
        k=1
    )[0]
    
    if url_category == 'phishing':
        url, risk_score = generate_phishing_url()
    elif url_category == 'legitimate':
        url, risk_score = generate_legitimate_url()
    else:
        url, risk_score = generate_moderate_url()
    
    # Generate timestamp within last 7 days
    days_ago = random.uniform(0, 7)
    timestamp = datetime.utcnow() - timedelta(days=days_ago)
    
    report = {
        'url': url,
        'region': region,
        'timestamp': timestamp.isoformat() + 'Z',
        'user_agent': random.choice([
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) Firefox/121.0',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/605.1'
        ]),
        'reported_by': random.choice(['browser-extension', 'api-test', 'automated-scan']),
        'metadata': {
            'auto_detected': random.choice([True, False]),
            'category': url_category
        }
    }
    
    # Only include risk_score if client is generating it (not ML mode)
    if include_risk_score:
        report['risk_score'] = risk_score
    
    # Set use_ml_model flag to tell API which scoring method to use
    if not include_risk_score:  # Only set if API will calculate
        report['use_ml_model'] = use_ml_model
    
    return report


def send_report(report: Dict, api_url: str) -> bool:
    """Send a report to the API"""
    try:
        response = requests.post(
            f"{api_url}/report",
            json=report,
            timeout=10
        )
        if response.status_code == 201:
            return True
        else:
            # Print error details for debugging
            try:
                error_detail = response.json()
                print(f"  API Error ({response.status_code}): {error_detail}")
            except:
                print(f"  API Error ({response.status_code}): {response.text[:200]}")
            return False
    except requests.exceptions.ConnectionError as e:
        print(f"  Connection Error: Cannot connect to {api_url}. Is the API running?")
        return False
    except Exception as e:
        print(f"  Error sending report: {e}")
        return False


def generate_batch(count: int, region: str = None, include_risk_score: bool = False, use_ml_model: bool = False) -> List[Dict]:
    """Generate a batch of reports
    
    Args:
        count: Number of reports to generate
        region: Target region
        include_risk_score: If False, API will calculate risk_score
        use_ml_model: If True, API uses ML model; if False, uses rule-based
    """
    reports = []
    for _ in range(count):
        report = generate_report(region, include_risk_score, use_ml_model)
        reports.append(report)
    return reports


def save_to_file(reports: List[Dict], filename: str):
    """Save reports to a JSON file"""
    with open(filename, 'w') as f:
        json.dump(reports, f, indent=2)
    print(f"Saved {len(reports)} reports to {filename}")


def send_batch_bulk(reports: List[Dict], api_url: str, batch_size: int = 500):
    """Send reports in bulk batches (much faster than one-by-one)"""
    total = len(reports)
    success_count = 0
    fail_count = 0
    
    print(f"Sending {total} reports to {api_url} in bulk batches (batch size: {batch_size})...")
    
    # Split into batches
    for batch_start in range(0, total, batch_size):
        batch_end = min(batch_start + batch_size, total)
        batch = reports[batch_start:batch_end]
        
        try:
            response = requests.post(
                f"{api_url}/report/bulk",
                json={"reports": batch},
                timeout=60
            )
            
            if response.status_code == 201:
                result = response.json()
                batch_success = result.get('successful', 0)
                batch_failed = result.get('failed', 0)
                success_count += batch_success
                fail_count += batch_failed
                
                print(f"Progress: {batch_end}/{total} ({success_count} success, {fail_count} failed)")
            else:
                # Fallback to individual requests for this batch
                print(f"  Bulk request failed ({response.status_code}), falling back to individual requests...")
                for report in batch:
                    if send_report(report, api_url):
                        success_count += 1
                    else:
                        fail_count += 1
                        
        except Exception as e:
            print(f"  Bulk batch error: {e}, falling back to individual requests...")
            for report in batch:
                if send_report(report, api_url):
                    success_count += 1
                else:
                    fail_count += 1
    
    print(f"\nCompleted: {success_count} successful, {fail_count} failed")
    return success_count, fail_count


def send_batch(reports: List[Dict], api_url: str, delay: float = 0, use_bulk: bool = True):
    """Send a batch of reports to the API (uses bulk endpoint if available)"""
    if use_bulk and len(reports) > 10:
        # Use bulk endpoint for efficiency
        return send_batch_bulk(reports, api_url, batch_size=500)
    else:
        # Fallback to one-by-one for small batches
        success_count = 0
        fail_count = 0
        
        print(f"Sending {len(reports)} reports to {api_url}...")
        
        for i, report in enumerate(reports, 1):
            if send_report(report, api_url):
                success_count += 1
            else:
                fail_count += 1
            
            if i % 100 == 0:
                print(f"Progress: {i}/{len(reports)} ({success_count} success, {fail_count} failed)")
            
            if delay > 0:
                time.sleep(delay)
        
        print(f"\nCompleted: {success_count} successful, {fail_count} failed")
        return success_count, fail_count


def main():
    parser = argparse.ArgumentParser(description='Generate synthetic phishing data')
    parser.add_argument('--count', type=int, default=1000, help='Number of reports to generate')
    parser.add_argument('--region', choices=['US', 'EU', 'ASIA'], help='Specific region (optional)')
    parser.add_argument('--output', type=str, help='Output JSON file (optional)')
    parser.add_argument('--send', action='store_true', help='Send reports to API')
    parser.add_argument('--api-url', type=str, default='http://localhost:8000', help='API endpoint')
    parser.add_argument('--delay', type=float, default=0, help='Delay between requests (seconds)')
    parser.add_argument('--balanced', action='store_true', help='Generate balanced data across regions')
    parser.add_argument('--ml-mode', action='store_true', help='ML mode: Let API calculate risk_score (recommended)')
    parser.add_argument('--no-bulk', action='store_true', help='Disable bulk sending (use one-by-one)')
    
    args = parser.parse_args()
    
    # Determine scoring method
    # When --ml-mode is used: API calculates using ML model
    # When --ml-mode is NOT used: API calculates using rule-based
    include_risk_score = False  # Always let API calculate (never send from client)
    use_ml_model = args.ml_mode  # True if --ml-mode flag is set
    
    if args.ml_mode:
        mode_text = "ML mode (API will calculate risk_score using ML model)"
    else:
        mode_text = "Rule-based mode (API will calculate risk_score using rule-based heuristic)"
    
    print(f"Generating {args.count} synthetic phishing reports... [{mode_text}]")
    
    if args.balanced:
        # Generate equal amounts for each region
        reports_per_region = args.count // len(REGIONS)
        reports = []
        for region in REGIONS:
            print(f"Generating {reports_per_region} reports for {region}...")
            reports.extend(generate_batch(reports_per_region, region, include_risk_score, use_ml_model))
        # Add remaining to random regions
        remaining = args.count - len(reports)
        if remaining > 0:
            reports.extend(generate_batch(remaining, include_risk_score=include_risk_score, use_ml_model=use_ml_model))
    else:
        reports = generate_batch(args.count, args.region, include_risk_score, use_ml_model)
    
    print(f"Generated {len(reports)} reports")
    
    # Calculate statistics (only if risk_score is present)
    if include_risk_score:
        high_risk = sum(1 for r in reports if r['risk_score'] >= 0.7)
        medium_risk = sum(1 for r in reports if 0.4 <= r['risk_score'] < 0.7)
        low_risk = sum(1 for r in reports if r['risk_score'] < 0.4)
        
        print(f"\nRisk Distribution:")
        print(f"  High Risk (≥0.7):   {high_risk} ({high_risk/len(reports)*100:.1f}%)")
        print(f"  Medium Risk (0.4-0.7): {medium_risk} ({medium_risk/len(reports)*100:.1f}%)")
        print(f"  Low Risk (<0.4):    {low_risk} ({low_risk/len(reports)*100:.1f}%)")
    else:
        print(f"\n⚠ ML Mode: Risk scores will be calculated by the API")
    
    # Region distribution
    print(f"\nRegion Distribution:")
    for region in REGIONS:
        count = sum(1 for r in reports if r['region'] == region)
        print(f"  {region}: {count} ({count/len(reports)*100:.1f}%)")
    
    # Save to file if requested
    if args.output:
        save_to_file(reports, args.output)
    
    # Send to API if requested
    if args.send:
        send_batch(reports, args.api_url, args.delay, use_bulk=not args.no_bulk)


if __name__ == '__main__':
    main()


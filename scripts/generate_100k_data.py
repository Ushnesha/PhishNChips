#!/usr/bin/env python3
"""
Generate 100k Phishing and Legitimate URLs with Pre-Calculated Risk Scores
Distributed across regions: US (50%), EU (30%), Asia (20%)
Sends directly to Elasticsearch via API

IMPORTANT: All generated reports include risk_score (pre-calculated using logical criteria).
The API will NOT recalculate risk_score - it uses the provided value directly.
This ensures fast ingestion without risk score calculation overhead.
"""
import random
import json
import requests
import re
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import time
import argparse
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))
try:
    from config_cloud import es_config
    from elasticsearch import Elasticsearch
    ES_AVAILABLE = True
except ImportError:
    ES_AVAILABLE = False
    print("Warning: Elasticsearch client not available, will use API only")


# ============================================================================
# URL GENERATION PATTERNS
# ============================================================================

SUSPICIOUS_DOMAINS = [
    'secure-login', 'account-verify', 'update-info', 'confirm-details',
    'banking-secure', 'paypal-security', 'apple-verify', 'amazon-update',
    'microsoft-account', 'google-security', 'facebook-login', 'netflix-payment',
    'chase-banking', 'wells-fargo', 'bankofamerica', 'citibank-secure',
    'ebay-verify', 'paypal-update', 'amazon-account', 'apple-id-verify'
]

SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', 
                   '.date', '.loan', '.click', '.download', '.review', '.science']

LEGITIMATE_TLDS = ['.com', '.org', '.net', '.edu', '.gov', '.io', '.co', '.uk', '.de', '.fr']

SUSPICIOUS_KEYWORDS = [
    'login', 'signin', 'verify', 'account', 'suspended', 'confirm',
    'update', 'secure', 'banking', 'password-reset', 'urgent', 'alert',
    'validation', 'authenticate', 'credentials', 'security-check',
    'unlock', 'reactivate', 'restore', 'recover', 'verify-identity'
]

BRAND_KEYWORDS = [
    'paypal', 'amazon', 'apple', 'microsoft', 'google', 'facebook',
    'netflix', 'ebay', 'chase', 'wells-fargo', 'bankofamerica', 'citibank'
]

LEGITIMATE_DOMAINS = [
    'google.com', 'github.com', 'stackoverflow.com', 'amazon.com',
    'microsoft.com', 'apple.com', 'wikipedia.org', 'reddit.com',
    'twitter.com', 'linkedin.com', 'youtube.com', 'facebook.com',
    'netflix.com', 'ebay.com', 'paypal.com', 'chase.com',
    'wellsfargo.com', 'bankofamerica.com', 'citibank.com'
]

IP_ADDRESSES = [
    '192.168.1.100', '10.0.0.50', '172.16.0.1', '203.0.113.0',
    '198.51.100.0', '93.184.216.34', '151.101.1.140', '185.199.108.153'
]

REGIONS = ['US', 'EU', 'ASIA']
REGION_DISTRIBUTION = {'US': 0.50, 'EU': 0.30, 'ASIA': 0.20}


# ============================================================================
# RISK SCORE CALCULATION (Logical Criteria)
# ============================================================================

def calculate_risk_score(url: str) -> float:
    """
    Calculate risk score using logical criteria
    Based on multiple phishing indicators
    """
    url_lower = url.lower()
    risk_score = 0.1  # Base score
    
    # Feature 1: HTTPS check (HTTP is more suspicious)
    if not url_lower.startswith('https'):
        risk_score += 0.2
    
    # Feature 2: Suspicious keywords (phishing attempts often use these)
    suspicious_keywords = ['login', 'verify', 'account', 'update', 'confirm', 
                          'secure', 'banking', 'suspended', 'urgent', 'alert']
    keyword_count = sum(1 for keyword in suspicious_keywords if keyword in url_lower)
    if keyword_count > 0:
        risk_score += min(0.3, 0.1 * keyword_count)  # Max 0.3 for keywords
    
    # Feature 3: Suspicious TLDs (often used for phishing)
    suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', 
                       '.work', '.date', '.loan', '.click', '.download']
    if any(url_lower.endswith(tld) for tld in suspicious_tlds):
        risk_score += 0.25
    
    # Feature 4: IP address in URL (very suspicious)
    if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url):
        risk_score += 0.3
    
    # Feature 5: Excessive subdomains (common in phishing)
    try:
        domain_parts = url.split('://')[1].split('/')[0].split('.')
        if len(domain_parts) > 3:
            risk_score += 0.15
    except:
        pass
    
    # Feature 6: Brand impersonation (phishing often mimics brands)
    brand_keywords = ['paypal', 'amazon', 'apple', 'microsoft', 'google', 
                     'facebook', 'netflix', 'ebay', 'chase', 'wells-fargo']
    if any(brand in url_lower for brand in brand_keywords):
        # If brand keyword + suspicious TLD = high risk
        if any(url_lower.endswith(tld) for tld in suspicious_tlds):
            risk_score += 0.25
        else:
            risk_score += 0.1
    
    # Feature 7: URL length (very long URLs are suspicious)
    if len(url) > 100:
        risk_score += 0.1
    
    # Feature 8: @ symbol (often used to obscure real domain)
    if '@' in url:
        risk_score += 0.25
    
    # Feature 9: Port number (unusual ports are suspicious)
    if ':' in url and url.split('://')[1].split('/')[0].count(':') > 0:
        try:
            port = int(url.split('://')[1].split('/')[0].split(':')[1])
            if port not in [80, 443, 8080]:
                risk_score += 0.15
        except:
            pass
    
    # Normalize to 0.0-1.0
    risk_score = min(max(risk_score, 0.0), 1.0)
    
    return round(risk_score, 3)


# ============================================================================
# URL GENERATION FUNCTIONS
# ============================================================================

def generate_phishing_url() -> Tuple[str, float]:
    """Generate a phishing URL with high risk score"""
    url_type = random.choice(['ip', 'suspicious-tld', 'brand-impersonation', 
                             'keyword-heavy', 'subdomain-spam', 'mixed'])
    
    if url_type == 'ip':
        # IP-based URL (very high risk)
        ip = random.choice(IP_ADDRESSES)
        keyword = random.choice(SUSPICIOUS_KEYWORDS)
        url = f"http://{ip}/{keyword}"
        risk_score = random.uniform(0.85, 1.0)
        
    elif url_type == 'suspicious-tld':
        # Suspicious TLD with phishing keywords
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        keyword = random.choice(SUSPICIOUS_KEYWORDS)
        protocol = 'http' if random.random() > 0.2 else 'https'
        url = f"{protocol}://{domain}{tld}/{keyword}"
        risk_score = random.uniform(0.75, 0.95)
        
    elif url_type == 'brand-impersonation':
        # Brand name + suspicious TLD
        brand = random.choice(BRAND_KEYWORDS)
        tld = random.choice(SUSPICIOUS_TLDS)
        keyword = random.choice(['verify', 'update', 'secure', 'login'])
        protocol = 'http' if random.random() > 0.3 else 'https'
        url = f"{protocol}://{brand}-{keyword}{tld}"
        risk_score = random.uniform(0.80, 0.98)
        
    elif url_type == 'keyword-heavy':
        # Multiple suspicious keywords
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        keywords = random.sample(SUSPICIOUS_KEYWORDS, random.randint(2, 4))
        path = '/'.join(keywords)
        protocol = 'http' if random.random() > 0.25 else 'https'
        url = f"{protocol}://{domain}{tld}/{path}"
        risk_score = random.uniform(0.70, 0.90)
        
    elif url_type == 'subdomain-spam':
        # Excessive subdomains
        subdomains = '.'.join([random.choice(SUSPICIOUS_DOMAINS) 
                              for _ in range(random.randint(4, 6))])
        tld = random.choice(SUSPICIOUS_TLDS)
        url = f"http://{subdomains}{tld}"
        risk_score = random.uniform(0.75, 0.92)
        
    else:  # mixed
        # Combination of suspicious features
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        keyword = random.choice(SUSPICIOUS_KEYWORDS)
        protocol = 'http' if random.random() > 0.3 else 'https'
        url = f"{protocol}://{domain}{tld}/{keyword}"
        risk_score = random.uniform(0.70, 0.95)
    
    # Recalculate with actual logic to ensure accuracy
    calculated_score = calculate_risk_score(url)
    # Use the higher of generated or calculated score
    risk_score = max(risk_score, calculated_score)
    
    return url, round(risk_score, 3)


def generate_legitimate_url() -> Tuple[str, float]:
    """Generate a legitimate URL with low risk score"""
    domain = random.choice(LEGITIMATE_DOMAINS)
    protocol = 'https' if random.random() > 0.05 else 'http'  # 95% HTTPS
    
    # Legitimate paths
    paths = ['', '/about', '/products', '/services', '/contact', '/blog', 
             '/docs', '/help', '/support', '/privacy', '/terms']
    path = random.choice(paths)
    
    url = f"{protocol}://{domain}{path}"
    
    # Calculate actual risk score
    risk_score = calculate_risk_score(url)
    
    # Ensure legitimate URLs have low scores
    if risk_score > 0.3:
        risk_score = random.uniform(0.0, 0.25)
    
    return url, round(risk_score, 3)


def generate_moderate_url() -> Tuple[str, float]:
    """Generate a URL with moderate risk score (edge cases)"""
    # Mix of legitimate domain with suspicious path
    if random.random() > 0.5:
        domain = random.choice(LEGITIMATE_DOMAINS)
        suspicious_path = f"/{random.choice(SUSPICIOUS_KEYWORDS)}"
        url = f"https://{domain}{suspicious_path}"
    else:
        # Legitimate-looking domain with suspicious TLD
        domain = random.choice(['secure', 'account', 'verify'])
        tld = random.choice(LEGITIMATE_TLDS)
        url = f"https://{domain}{tld}"
    
    risk_score = calculate_risk_score(url)
    # Moderate range
    risk_score = max(0.3, min(0.7, risk_score))
    
    return url, round(risk_score, 3)


# ============================================================================
# DATA GENERATION AND SENDING
# ============================================================================

def generate_report(url: str, risk_score: float, region: str) -> Dict:
    """Generate a phishing report document with complete input data (risk_score included)"""
    return {
        'url': url,
        'risk_score': risk_score,  # Pre-calculated, ready for ES ingestion
        'region': region,
        'timestamp': (datetime.now() - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )).isoformat() + 'Z',  # ISO format with Z
        'source': 'bulk_generator_100k',
        'is_phishing': 1 if risk_score >= 0.7 else 0
    }


def send_batch_to_api(reports: List[Dict], api_url: str, batch_size: int = 100):
    """Send reports to API in batches (with risk_score already calculated)"""
    success_count = 0
    fail_count = 0
    
    for i in range(0, len(reports), batch_size):
        batch = reports[i:i + batch_size]
        
        # Ensure all reports have risk_score (should already be calculated)
        for report in batch:
            if 'risk_score' not in report or report['risk_score'] is None:
                # Fallback: calculate if somehow missing
                report['risk_score'] = calculate_risk_score(report['url'])
        
        # Format for bulk endpoint: wrap in "reports" key
        bulk_payload = {"reports": batch}
        
        try:
            response = requests.post(
                f"{api_url}/report/bulk",
                json=bulk_payload,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                success_count += len(batch)
            else:
                fail_count += len(batch)
                print(f"  Batch {i//batch_size + 1} failed: {response.status_code}")
                
        except Exception as e:
            fail_count += len(batch)
            print(f"  Batch {i//batch_size + 1} error: {str(e)[:50]}")
    
    return success_count, fail_count


def send_batch_to_elasticsearch(reports: List[Dict], batch_size: int = 10000):
    """Send reports directly to Elasticsearch"""
    if not ES_AVAILABLE:
        return 0, len(reports)
    
    try:
        es_client = Elasticsearch(**es_config.get_client_args())
        success_count = 0
        fail_count = 0
        
        for i in range(0, len(reports), batch_size):
            batch = reports[i:i + batch_size]
            actions = []
            
            for report in batch:
                region = report['region']
                index_name = f"phish-{region.lower()}"
                
                action = {
                    "_index": index_name,
                    "_source": report
                }
                actions.append(action)
            
            # Bulk index
            from elasticsearch.helpers import bulk
            try:
                success, failed = bulk(es_client, actions, refresh='wait_for')
                success_count += success
                fail_count += len(failed) if failed else 0
            except Exception as e:
                fail_count += len(batch)
                print(f"  Batch {i//batch_size + 1} error: {str(e)[:50]}")
        
        return success_count, fail_count
        
    except Exception as e:
        print(f"Error connecting to Elasticsearch: {e}")
        return 0, len(reports)


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Generate 100k phishing and legitimate URLs with risk scores'
    )
    parser.add_argument('--total', type=int, default=100000, 
                       help='Total number of URLs to generate (default: 100000, use 1000000 for 1M demo)')
    parser.add_argument('--phishing-ratio', type=float, default=0.6,
                       help='Ratio of phishing URLs (default: 0.6 = 60%%)')
    parser.add_argument('--api-url', type=str, default='http://localhost:8000',
                       help='API URL for sending data (default: http://localhost:8000)')
    parser.add_argument('--use-es', action='store_true',
                       help='Send directly to Elasticsearch (instead of API)')
    parser.add_argument('--batch-size', type=int, default=500,
                       help='Batch size for sending (default: 500)')
    parser.add_argument('--save-file', type=str, default=None,
                       help='Save generated data to JSON file')
    parser.add_argument('--delay', type=float, default=0.1,
                       help='Delay between batches in seconds (default: 0.1)')
    
    args = parser.parse_args()
    
    total = args.total
    phishing_count = int(total * args.phishing_ratio)
    legitimate_count = total - phishing_count
    
    # Regional distribution
    us_count = int(total * REGION_DISTRIBUTION['US'])
    eu_count = int(total * REGION_DISTRIBUTION['EU'])
    asia_count = total - us_count - eu_count
    
    print("=" * 70)
    print("PhishNChips 100k Data Generator")
    print("=" * 70)
    print(f"Total URLs: {total:,}")
    print(f"  - Phishing URLs: {phishing_count:,} ({args.phishing_ratio*100:.1f}%)")
    print(f"  - Legitimate URLs: {legitimate_count:,} ({(1-args.phishing_ratio)*100:.1f}%)")
    print(f"\nRegional Distribution:")
    print(f"  - US: {us_count:,} ({REGION_DISTRIBUTION['US']*100:.0f}%)")
    print(f"  - EU: {eu_count:,} ({REGION_DISTRIBUTION['EU']*100:.0f}%)")
    print(f"  - Asia: {asia_count:,} ({REGION_DISTRIBUTION['ASIA']*100:.0f}%)")
    print("\n⚠️  NOTE: All reports include pre-calculated risk_score")
    print("    API will NOT recalculate risk_score (uses provided value)")
    print("=" * 70)
    
    # Generate reports with pre-calculated risk_score
    print("\nGenerating URLs with pre-calculated risk_score...")
    reports = []
    
    # Generate phishing URLs (with risk_score already calculated)
    for i in range(phishing_count):
        url, risk_score = generate_phishing_url()  # risk_score calculated here
        # Distribute across regions
        if i < phishing_count * REGION_DISTRIBUTION['US']:
            region = 'US'
        elif i < phishing_count * (REGION_DISTRIBUTION['US'] + REGION_DISTRIBUTION['EU']):
            region = 'EU'
        else:
            region = 'ASIA'
        
        # Generate report with risk_score included (API will use this, not recalculate)
        report = generate_report(url, risk_score, region)
        # Ensure risk_score is present and not None
        assert report['risk_score'] is not None, f"Risk score missing for URL: {url}"
        reports.append(report)
        
        if (i + 1) % 10000 == 0:
            print(f"  Generated {i + 1:,} phishing URLs (risk_score: {risk_score:.3f})...")
    
    # Generate legitimate URLs (with risk_score already calculated)
    for i in range(legitimate_count):
        url, risk_score = generate_legitimate_url()  # risk_score calculated here
        # Distribute across regions
        if i < legitimate_count * REGION_DISTRIBUTION['US']:
            region = 'US'
        elif i < legitimate_count * (REGION_DISTRIBUTION['US'] + REGION_DISTRIBUTION['EU']):
            region = 'EU'
        else:
            region = 'ASIA'
        
        # Generate report with risk_score included (API will use this, not recalculate)
        report = generate_report(url, risk_score, region)
        # Ensure risk_score is present and not None
        assert report['risk_score'] is not None, f"Risk score missing for URL: {url}"
        reports.append(report)
        
        if (i + 1) % 10000 == 0:
            print(f"  Generated {i + 1:,} legitimate URLs (risk_score: {risk_score:.3f})...")
    
    # Verify all reports have risk_score
    missing_scores = [i for i, r in enumerate(reports) if r.get('risk_score') is None]
    if missing_scores:
        print(f"\n⚠️  WARNING: {len(missing_scores)} reports missing risk_score! Calculating now...")
        for idx in missing_scores:
            reports[idx]['risk_score'] = calculate_risk_score(reports[idx]['url'])
    
    # Shuffle to mix phishing and legitimate
    random.shuffle(reports)
    
    print(f"\n✅ Generated {len(reports):,} reports (all with pre-calculated risk_score)")
    
    # Calculate statistics
    risk_scores = [r['risk_score'] for r in reports]
    phishing_reports = [r for r in reports if r['risk_score'] >= 0.7]
    legitimate_reports = [r for r in reports if r['risk_score'] < 0.7]
    
    print(f"\nStatistics:")
    print(f"  - Average risk score: {sum(risk_scores)/len(risk_scores):.3f}")
    print(f"  - High risk (≥0.7): {len(phishing_reports):,} ({len(phishing_reports)/len(reports)*100:.1f}%)")
    print(f"  - Low risk (<0.7): {len(legitimate_reports):,} ({len(legitimate_reports)/len(reports)*100:.1f}%)")
    print(f"  - Min risk score: {min(risk_scores):.3f}")
    print(f"  - Max risk score: {max(risk_scores):.3f}")
    
    # Regional breakdown
    print(f"\nRegional Breakdown:")
    for region in REGIONS:
        region_reports = [r for r in reports if r['region'] == region]
        region_avg = sum(r['risk_score'] for r in region_reports) / len(region_reports)
        print(f"  - {region}: {len(region_reports):,} reports, avg risk: {region_avg:.3f}")
    
    # Save to file if requested
    if args.save_file:
        print(f"\nSaving to {args.save_file}...")
        with open(args.save_file, 'w') as f:
            json.dump(reports, f, indent=2)
        print(f"✅ Saved {len(reports):,} reports to {args.save_file}")
    
    # Send to Elasticsearch or API
    if args.use_es or args.api_url:
        print(f"\nSending to {'Elasticsearch' if args.use_es else 'API'}...")
        start_time = time.time()
        
        if args.use_es:
            success, failed = send_batch_to_elasticsearch(reports, args.batch_size)
        else:
            success, failed = send_batch_to_api(reports, args.api_url, args.batch_size)
            time.sleep(args.delay)
        
        elapsed = time.time() - start_time
        
        print(f"\n✅ Sent {success:,} reports successfully")
        if failed > 0:
            print(f"⚠️  Failed: {failed:,} reports")
        print(f"⏱️  Time: {elapsed:.2f} seconds ({len(reports)/elapsed:.0f} reports/sec)")
    
    print("\n" + "=" * 70)
    print("✅ Data generation complete!")
    print("=" * 70)


if __name__ == '__main__':
    main()


# 100k Data Generator Script

## Overview

`generate_100k_data.py` generates 100,000 URLs (phishing and legitimate) with logical risk scores and distributes them across regions:
- **US**: 50,000 (50%)
- **EU**: 30,000 (30%)
- **Asia**: 20,000 (20%)

## Risk Score Calculation (Logical Criteria)

The script uses **9 logical criteria** to calculate risk scores:

1. **HTTPS Check**: HTTP URLs get +0.2 (less secure)
2. **Suspicious Keywords**: Keywords like 'login', 'verify', 'account' add up to +0.3
3. **Suspicious TLDs**: `.tk`, `.ml`, `.ga`, etc. add +0.25
4. **IP Address**: URLs with IP addresses get +0.3 (very suspicious)
5. **Excessive Subdomains**: More than 3 subdomains add +0.15
6. **Brand Impersonation**: Brand names + suspicious TLD add +0.25
7. **URL Length**: Very long URLs (>100 chars) add +0.1
8. **@ Symbol**: URLs with @ add +0.25 (obscures real domain)
9. **Unusual Port**: Non-standard ports add +0.15

**Final score**: Sum of all applicable criteria, normalized to 0.0-1.0

## Usage

### Basic Usage (Send to API)

```bash
cd scripts
python3 generate_100k_data.py
```

This will:
- Generate 100k URLs (60% phishing, 40% legitimate by default)
- Send to API at `http://localhost:8000`
- Distribute across US (50%), EU (30%), Asia (20%)

### Send Directly to Elasticsearch

```bash
python3 generate_100k_data.py --use-es
```

### Custom Options

```bash
python3 generate_100k_data.py \
  --total 100000 \
  --phishing-ratio 0.6 \
  --api-url http://localhost:8000 \
  --batch-size 500 \
  --save-file data_100k.json
```

### Options

- `--total`: Total number of URLs (default: 100000)
- `--phishing-ratio`: Ratio of phishing URLs (default: 0.6 = 60%)
- `--api-url`: API URL (default: http://localhost:8000)
- `--use-es`: Send directly to Elasticsearch (instead of API)
- `--batch-size`: Batch size for sending (default: 500)
- `--save-file`: Save generated data to JSON file
- `--delay`: Delay between batches in seconds (default: 0.1)

## Examples

### Generate 100k and save to file

```bash
python3 generate_100k_data.py --save-file data_100k.json
```

### Generate 50k URLs (30k phishing, 20k legitimate)

```bash
python3 generate_100k_data.py --total 50000 --phishing-ratio 0.6
```

### Generate and send to cloud Elasticsearch

```bash
python3 generate_100k_data.py --use-es
```

## Output

The script shows:
- Total URLs generated
- Phishing vs legitimate breakdown
- Regional distribution
- Risk score statistics
- Sending progress and results

Example output:
```
======================================================================
PhishNChips 100k Data Generator
======================================================================
Total URLs: 100,000
  - Phishing URLs: 60,000 (60.0%)
  - Legitimate URLs: 40,000 (40.0%)

Regional Distribution:
  - US: 50,000 (50%)
  - EU: 30,000 (30%)
  - Asia: 20,000 (20%)
======================================================================

Generating URLs...
  Generated 10,000 phishing URLs...
  Generated 20,000 phishing URLs...
  ...
✅ Generated 100,000 reports

Statistics:
  - Average risk score: 0.523
  - High risk (≥0.7): 60,234 (60.2%)
  - Low risk (<0.7): 39,766 (39.8%)
  - Min risk score: 0.000
  - Max risk score: 1.000

Regional Breakdown:
  - US: 50,000 reports, avg risk: 0.521
  - EU: 30,000 reports, avg risk: 0.525
  - Asia: 20,000 reports, avg risk: 0.527

Sending to API...
✅ Sent 100,000 reports successfully
⏱️  Time: 45.23 seconds (2211 reports/sec)
```

## Risk Score Distribution

- **Phishing URLs**: Risk scores typically 0.70-1.00
- **Legitimate URLs**: Risk scores typically 0.00-0.30
- **Edge Cases**: Some moderate scores (0.30-0.70) for ambiguous URLs

## Data Format

Each report contains:
```json
{
  "url": "http://secure-login.tk/verify",
  "risk_score": 0.850,
  "region": "US",
  "timestamp": "2024-01-15T10:30:45",
  "source": "bulk_generator",
  "is_phishing": 1
}
```

## Performance

- **Generation**: ~10,000 URLs/second
- **API Sending**: ~2,000-5,000 reports/second (depends on API)
- **ES Direct**: ~5,000-10,000 reports/second (depends on ES)

## Requirements

- Python 3.9+
- `requests` library (for API)
- `elasticsearch` library (for direct ES, optional)
- API running (if using `--api-url`)
- Elasticsearch accessible (if using `--use-es`)


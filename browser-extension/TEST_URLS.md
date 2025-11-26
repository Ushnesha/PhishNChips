# Test URLs for PhishNChips Extension

These URLs are designed to test the risk scoring algorithm. They contain suspicious patterns but are **safe for testing purposes**.

## High Risk Test URLs (Risk Score ~0.6-0.9)

### 1. Suspicious TLD + Keywords (Expected Risk: ~0.65)
```
http://login-verify-account.tk/secure
```
**Why it's risky:**
- Uses `.tk` TLD (suspicious)
- Contains "login", "verify", "account" keywords
- No HTTPS

### 2. IP Address + Login (Expected Risk: ~0.5-0.6)
```
http://192.168.1.100/login
```
**Why it's risky:**
- Uses IP address instead of domain
- Contains "login" keyword
- No HTTPS

### 3. Suspicious Domain + Banking Keywords (Expected Risk: ~0.7)
```
http://secure-banking-update.ml/verify
```
**Why it's risky:**
- Uses `.ml` TLD (suspicious)
- Contains "secure", "banking", "update", "verify" keywords
- No HTTPS

### 4. URL Shortener (Expected Risk: ~0.3-0.4)
```
http://bit.ly/suspicious-link
```
**Why it's risky:**
- URL shortener (bit.ly)
- No HTTPS

### 5. Excessive Subdomains (Expected Risk: ~0.4-0.5)
```
http://a.b.c.d.e.f.example.com/login
```
**Why it's risky:**
- More than 4 subdomains
- Contains "login" keyword

### 6. @ Symbol in URL (Expected Risk: ~0.5-0.6)
```
http://example.com@malicious-site.tk
```
**Why it's risky:**
- Contains @ symbol (obscures real domain)
- Suspicious TLD

## Medium Risk Test URLs (Risk Score ~0.3-0.6)

### 7. Suspicious Keywords Only
```
http://account-suspended-confirm.example.com
```
**Why it's risky:**
- Contains "account", "suspended", "confirm" keywords
- No HTTPS

### 8. Long Domain Name
```
http://very-long-suspicious-domain-name-that-exceeds-fifty-characters.example.com
```
**Why it's risky:**
- Domain name > 50 characters
- No HTTPS

## Low Risk Test URLs (Risk Score ~0.0-0.3)

### 9. Legitimate HTTPS Site
```
https://www.google.com
```
**Why it's safe:**
- HTTPS enabled
- Legitimate domain
- No suspicious patterns

### 10. Standard HTTP Site
```
http://example.com
```
**Why it's low risk:**
- No HTTPS (adds ~0.2 risk)
- No suspicious patterns

## Testing Instructions

1. **Install the extension** (if not already installed)
2. **Visit one of the high-risk URLs** above
3. **Click the extension icon** to see the risk score
4. **Verify the analysis:**
   - Risk score should be displayed
   - Security indicators should show detected features
   - Status badge should show "Warning" or "Dangerous"

## Expected Risk Scores

Based on the extension's algorithm:

| URL Pattern | Risk Score | Status |
|------------|------------|--------|
| Suspicious TLD + Keywords + No HTTPS | 0.6-0.9 | Dangerous |
| IP Address + Keywords | 0.5-0.7 | Warning/Dangerous |
| Suspicious TLD only | 0.25-0.4 | Warning |
| URL Shortener | 0.15-0.3 | Safe/Warning |
| HTTPS + Legitimate | 0.0-0.2 | Safe |

## Important Notes

⚠️ **These are TEST URLs only!**
- Some domains (like `.tk`, `.ml`) are real TLDs and may be used by actual malicious sites
- Do NOT visit actual suspicious domains
- These examples are for testing the extension's detection logic only
- Always use HTTPS for real websites

## Creating Your Own Test URL

You can create test URLs with these patterns:

1. **High Risk:**
   - `http://[suspicious-keyword]-[suspicious-keyword].[suspicious-tld]/[path]`
   - Example: `http://login-verify-account.tk/secure`

2. **Medium Risk:**
   - `http://[suspicious-keyword].example.com`
   - Example: `http://account-suspended.example.com`

3. **Low Risk:**
   - `https://www.[legitimate-domain].com`
   - Example: `https://www.google.com`

## Testing the Extension

1. Visit: `http://login-verify-account.tk/secure` (or any high-risk test URL)
2. Click the extension icon
3. You should see:
   - Risk Score: ~0.6-0.9
   - Status: "Warning" or "Dangerous"
   - Security Indicators showing detected features
4. Click "Report Threat" to send to backend API


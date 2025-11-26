# PhishNChips Browser Extension - User Guide

## What Does the Browser Extension Do?

The PhishNChips browser extension is a **real-time phishing detection and reporting tool** that:

1. **Automatically analyzes** every website you visit
2. **Calculates a risk score** based on multiple security indicators
3. **Reports suspicious sites** to the distributed Elasticsearch backend
4. **Shows visual warnings** for high-risk websites
5. **Allows manual reporting** of suspicious URLs

## Key Features

### 1. **Automatic URL Analysis**
- Monitors all page navigations in real-time
- Analyzes URLs using heuristic detection algorithms
- Checks for multiple phishing indicators (see below)

### 2. **Risk Scoring**
The extension calculates a risk score (0.0 to 1.0) based on:
- **HTTPS presence**: Missing HTTPS increases risk
- **Suspicious keywords**: login, verify, account, suspended, etc.
- **Suspicious TLDs**: .tk, .ml, .ga, .cf, .gq, .xyz, etc.
- **IP addresses**: URLs using IP instead of domain names
- **Excessive subdomains**: More than 4 subdomains
- **URL shorteners**: bit.ly, tinyurl.com, etc.
- **@ symbols**: Often used to obscure real domains
- **Unusual ports**: Non-standard ports (not 80/443)
- **Long domain names**: Domains longer than 50 characters

### 3. **Visual Indicators**
- **Badge icon**: Shows "!" badge for high-risk sites (risk ≥ 0.7)
- **Popup interface**: Displays risk score, status, and security indicators
- **Notifications**: Browser notifications for dangerous sites

### 4. **Distributed Intelligence**
- Sends reports to the FastAPI backend (`http://localhost:8000`)
- Backend stores data in Elasticsearch (distributed across regions)
- Enables global threat intelligence sharing

### 5. **Offline Support**
- Queues reports when API is unavailable
- Automatically retries pending reports every 5 minutes

## How to Install

### Step 1: Prepare the Extension

1. Navigate to the browser extension directory:
```bash
cd PhishNChips/browser-extension
```

2. Create icon files (if they don't exist):
   - `icons/icon16.png` (16x16 pixels)
   - `icons/icon32.png` (32x32 pixels)
   - `icons/icon48.png` (48x48 pixels)
   - `icons/icon128.png` (128x128 pixels)

   You can use any image editor or online tool to create these icons with a security/shield theme.

### Step 2: Load in Chrome

1. Open Google Chrome
2. Navigate to `chrome://extensions/`
3. Enable **"Developer mode"** (toggle in top right corner)
4. Click **"Load unpacked"**
5. Select the `browser-extension` folder:
   ```
   /path/to/Proj_app/PhishNChips/browser-extension
   ```
6. The extension should now appear in your extensions list

### Step 3: Verify Installation

1. Check that the PhishNChips icon appears in your Chrome toolbar
2. Click the icon to open the popup
3. You should see the extension interface

## How to Use

### Basic Usage

1. **Browse normally**: The extension automatically analyzes every page you visit
2. **Check risk score**: Click the extension icon to see the current page's risk score
3. **View indicators**: See which security features triggered the risk score

### Manual Reporting

1. Visit a suspicious website
2. Click the PhishNChips extension icon
3. Review the risk score and indicators
4. Click **"Report Threat"** to send the URL to the backend
5. The report is sent to Elasticsearch for global threat intelligence

### Understanding the Popup Interface

When you click the extension icon, you'll see:

- **Status Badge**: 
  - 🟢 **Safe** (risk < 0.4)
  - 🟡 **Warning** (risk 0.4-0.7)
  - 🔴 **Dangerous** (risk ≥ 0.7)

- **Risk Score Bar**: Visual representation of risk (0-100%)

- **Security Indicators**: List of detected features:
  - ✅ Safe features (HTTPS, normal TLD, etc.)
  - ⚠️ Risk features (suspicious keywords, IP address, etc.)

- **Actions**:
  - **Report Threat**: Manually report the current URL
  - **Refresh**: Re-analyze the current page

- **Stats**:
  - **Region**: Your assigned region (US, EU, ASIA)
  - **Pending Reports**: Number of queued reports waiting to be sent

## Configuration

### Change API Endpoint

If your API is running on a different URL:

1. Open `background.js`
2. Find the line:
   ```javascript
   const API_ENDPOINT = 'http://localhost:8000';
   ```
3. Change it to your API URL:
   ```javascript
   const API_ENDPOINT = 'http://your-api-url:8000';
   ```
4. Reload the extension in `chrome://extensions/`

### Change Region

The extension defaults to "US" region. To change:

1. Open browser console (F12)
2. Run:
   ```javascript
   localStorage.setItem('phishnchips_region', 'EU'); // or 'ASIA'
   ```

### Adjust Risk Threshold

To change when automatic alerts are triggered:

1. Open `background.js`
2. Find:
   ```javascript
   const THREAT_THRESHOLD = 0.7;
   ```
3. Change to your desired threshold (0.0 to 1.0)

## Testing the Extension

### Test with Suspicious URLs

Try visiting these test URLs to see the extension in action:

1. **High Risk**: `http://login-verify-account.tk/secure` (suspicious TLD + keywords)
2. **Medium Risk**: `http://192.168.1.1/login` (IP address)
3. **Low Risk**: `https://www.google.com` (legitimate site)

### Verify Backend Integration

1. **Start the API**:
   ```bash
   cd PhishNChips
   python3 -m uvicorn backend.main_cloud_ready:app --reload --port 8000
   ```

2. **Visit a suspicious site** (or click "Report Threat" on any site)

3. **Check API logs** to see the report being received:
   ```
   INFO: POST /report - URL reported successfully
   ```

4. **Verify in Elasticsearch**:
   ```bash
   # Check if the URL was indexed
   curl "http://localhost:9200/phish-*/_search?q=url:your-test-url"
   ```

## How It Works Internally

### 1. Background Service Worker (`background.js`)

- Listens to `chrome.webNavigation.onCompleted` events
- Calculates risk score for each visited URL
- Sends reports to the API when risk ≥ threshold
- Manages offline queue for failed reports

### 2. Content Script (`content.js`)

- Runs on every web page
- Detects suspicious page features:
  - Login forms on non-HTTPS pages
  - Suspicious JavaScript patterns
  - Page metadata collection
- Sends metadata to background script

### 3. Popup Interface (`popup.html` + `popup.js`)

- Shows current page analysis
- Displays risk score and indicators
- Allows manual reporting
- Shows statistics and pending reports

### 4. Data Flow

```
User visits website
    ↓
Content Script analyzes page
    ↓
Background Script calculates risk score
    ↓
If risk ≥ threshold:
    ↓
POST to API: http://localhost:8000/report
    ↓
API stores in Elasticsearch (distributed)
    ↓
Data available globally for threat intelligence
```

## Troubleshooting

### Extension Not Working

1. **Check API is running**: The extension needs the backend API at `http://localhost:8000`
2. **Check console**: Open `chrome://extensions/` → Click "Inspect views: service worker" to see errors
3. **Reload extension**: Click the reload icon in `chrome://extensions/`

### Reports Not Sending

1. **Check API endpoint**: Verify `API_ENDPOINT` in `background.js` matches your API URL
2. **Check CORS**: Ensure your API allows requests from `chrome-extension://` origin
3. **Check pending reports**: Open popup to see if reports are queued

### No Badge Appearing

- Badge only appears for high-risk sites (risk ≥ 0.7)
- Try visiting a suspicious URL to trigger the badge
- Check `THREAT_THRESHOLD` in `background.js`

### Extension Icon Missing

- Make sure icon files exist in `icons/` folder
- Reload the extension after adding icons
- Check `manifest.json` for correct icon paths

## Integration with Distributed System

The extension is part of the distributed phishing intelligence platform:

1. **Data Collection**: Extension collects URLs from users
2. **Regional Distribution**: Reports tagged with region (US, EU, ASIA)
3. **Elasticsearch Storage**: Data stored in regional indices (`phish-us`, `phish-eu`, `phish-asia`)
4. **Global Index**: Also stored in `phish-global` for cross-region queries
5. **ML Analysis**: Backend can use ML models to calculate risk scores
6. **Real-time Analytics**: Data available in Kibana dashboards

## Security & Privacy

- **Local Analysis**: Risk scoring happens locally in the browser
- **No Data Collection**: Only suspicious URLs are sent to the backend
- **User Control**: Manual reporting requires user action
- **Offline Mode**: Reports queued locally if API unavailable
- **No Tracking**: Extension doesn't track browsing history, only analyzes current page

## Next Steps

1. **Install the extension** following the steps above
2. **Start the API** backend
3. **Browse normally** and observe automatic analysis
4. **Test manual reporting** on suspicious sites
5. **Check Elasticsearch** to see collected data
6. **View Kibana dashboards** for analytics

## Example Workflow

```
1. User visits: http://login-verify-account.tk/secure
   ↓
2. Extension analyzes URL:
   - Suspicious TLD (.tk) → +0.25
   - Suspicious keywords (login, verify) → +0.15
   - No HTTPS → +0.2
   - Total risk: 0.6
   ↓
3. Risk < 0.7 threshold, no auto-report
   ↓
4. User clicks extension icon, sees "Warning" status
   ↓
5. User clicks "Report Threat"
   ↓
6. Extension sends POST to API:
   POST http://localhost:8000/report
   {
     "url": "http://login-verify-account.tk/secure",
     "risk_score": 0.6,
     "region": "US",
     "timestamp": "2025-01-15T10:30:00Z",
     "reported_by": "browser-extension"
   }
   ↓
7. API stores in Elasticsearch:
   - phish-us index (regional)
   - phish-global index (global)
   ↓
8. Data available for threat intelligence analysis
```


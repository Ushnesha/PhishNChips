# PhishNChips Browser Extension

## Installation

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable "Developer mode" in the top right
3. Click "Load unpacked"
4. Select the `browser-extension` folder

## Creating Icons

Create icon files in the `icons` folder:
- `icon16.png` (16x16 pixels)
- `icon32.png` (32x32 pixels)
- `icon48.png` (48x48 pixels)
- `icon128.png` (128x128 pixels)

You can use any image editor or online tool to create these icons with a shield or security theme.

For development, you can also use placeholder icons generated with:
```bash
# Run from the browser-extension directory
python3 ../scripts/generate_icons.py
```

## Features

- **Automatic URL Analysis**: Analyzes visited URLs using heuristic detection
- **Risk Scoring**: Calculates risk scores based on multiple indicators
- **Manual Reporting**: Report suspicious sites through the popup interface
- **Distributed Intelligence**: Sends reports to the distributed Elasticsearch backend
- **Offline Support**: Queues reports when API is unavailable

## Configuration

The extension connects to the API at `http://localhost:8000` by default. To change this, edit `API_ENDPOINT` in `background.js`.

## Security Indicators

The extension checks for:
- HTTPS presence
- Suspicious keywords (login, verify, etc.)
- Suspicious TLDs (.tk, .ml, etc.)
- IP addresses instead of domain names
- Excessive subdomains
- URL shorteners
- @ symbols in URLs
- Unusual ports
- Insecure login forms


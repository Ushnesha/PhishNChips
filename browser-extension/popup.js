/**
 * PhishNChips Browser Extension - Popup Script
 */

let currentUrl = '';
let currentAnalysis = null;

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
  await loadCurrentTab();
  setupEventListeners();
});

/**
 * Load and analyze current tab
 */
async function loadCurrentTab() {
  try {
    // Get current tab
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    currentUrl = tab.url;

    // Skip chrome:// URLs
    if (currentUrl.startsWith('chrome://') || currentUrl.startsWith('chrome-extension://')) {
      showMessage('Cannot analyze Chrome internal pages');
      return;
    }

    // Check if we have cached analysis
    const storageKey = `analysis_${tab.id}`;
    const result = await chrome.storage.local.get(storageKey);
    
    if (result[storageKey] && (Date.now() - result[storageKey].timestamp) < 300000) {
      // Use cached analysis (less than 5 minutes old)
      currentAnalysis = result[storageKey];
      displayAnalysis();
    } else {
      // Perform new analysis
      // Try background script first, but with immediate fallback
      const timeoutId = setTimeout(() => {
        // Timeout fallback - use local calculation
        console.warn('Background script timeout, using local calculation');
        const localScore = calculateRiskScoreLocal(currentUrl);
        currentAnalysis = {
          url: currentUrl,
          riskScore: localScore.riskScore,
          features: localScore.features,
          timestamp: Date.now()
        };
        displayAnalysis();
      }, 2000); // 2 second timeout
      
      // Try to get analysis from background script
      chrome.runtime.sendMessage(
        { action: 'analyzeUrl', url: currentUrl },
        (response) => {
          clearTimeout(timeoutId);
          
          // Check for Chrome extension errors
          if (chrome.runtime.lastError) {
            console.warn('Background script error:', chrome.runtime.lastError.message);
            // Fallback to local calculation
            const localScore = calculateRiskScoreLocal(currentUrl);
            currentAnalysis = {
              url: currentUrl,
              riskScore: localScore.riskScore,
              features: localScore.features,
              timestamp: Date.now()
            };
            displayAnalysis();
            return;
          }
          
          if (response && response.riskScore !== undefined) {
            // Success - use background script result
            currentAnalysis = {
              url: currentUrl,
              riskScore: response.riskScore,
              features: response.features || {},
              timestamp: Date.now()
            };
            displayAnalysis();
          } else {
            // No response - use local calculation
            console.warn('Background script did not respond, calculating locally');
            const localScore = calculateRiskScoreLocal(currentUrl);
            currentAnalysis = {
              url: currentUrl,
              riskScore: localScore.riskScore,
              features: localScore.features,
              timestamp: Date.now()
            };
            displayAnalysis();
          }
        }
      );
    }

    // Load stats
    loadStats();
  } catch (error) {
    console.error('Error loading tab:', error);
    showMessage('Error analyzing page');
  }
}

/**
 * Display analysis results
 */
function displayAnalysis() {
  if (!currentAnalysis) return;

  const { riskScore, features } = currentAnalysis;

  // Hide loading, show content
  document.getElementById('loading').style.display = 'none';
  document.getElementById('content').style.display = 'block';

  // Update URL display
  document.getElementById('urlDisplay').textContent = currentUrl;

  // Update status badge
  const statusBadge = document.getElementById('statusBadge');
  if (riskScore < 0.4) {
    statusBadge.className = 'status-badge status-safe';
    statusBadge.textContent = 'Safe';
  } else if (riskScore < 0.7) {
    statusBadge.className = 'status-badge status-warning';
    statusBadge.textContent = 'Warning';
  } else {
    statusBadge.className = 'status-badge status-danger';
    statusBadge.textContent = 'Dangerous';
  }

  // Update risk meter
  const riskFill = document.getElementById('riskFill');
  const percentage = Math.round(riskScore * 100);
  riskFill.style.width = `${percentage}%`;
  riskFill.textContent = `${percentage}%`;

  // Update features list
  displayFeatures(features);
}

/**
 * Display security features
 */
function displayFeatures(features) {
  const featuresList = document.getElementById('featuresList');
  
  // Clear existing features except title
  const title = featuresList.querySelector('h3');
  featuresList.innerHTML = '';
  featuresList.appendChild(title);

  const featureChecks = [
    { key: 'hasHTTPS', safe: true, label: 'HTTPS Enabled' },
    { key: 'isIPAddress', safe: false, label: 'IP Address URL' },
    { key: 'hasSuspiciousKeyword', safe: false, label: 'Suspicious Keywords' },
    { key: 'hasSuspiciousTLD', safe: false, label: 'Suspicious Domain' },
    { key: 'hasExcessiveSubdomains', safe: false, label: 'Excessive Subdomains' },
    { key: 'isUrlShortener', safe: false, label: 'URL Shortener' },
    { key: 'hasAtSymbol', safe: false, label: 'Contains @ Symbol' },
    { key: 'hasUnusualPort', safe: false, label: 'Unusual Port' }
  ];

  featureChecks.forEach(check => {
    if (features.hasOwnProperty(check.key)) {
      const featureValue = features[check.key];
      const isGood = check.safe ? featureValue : !featureValue;
      
      const item = document.createElement('div');
      item.className = 'feature-item';
      
      const icon = document.createElement('div');
      icon.className = `feature-icon ${isGood ? 'feature-safe' : 'feature-danger'}`;
      icon.textContent = isGood ? 'OK' : 'X';
      
      const label = document.createElement('span');
      label.textContent = check.label;
      
      item.appendChild(icon);
      item.appendChild(label);
      featuresList.appendChild(item);
    }
  });
}

/**
 * Load statistics
 */
async function loadStats() {
  try {
    // Get region (default to US)
    const region = localStorage.getItem('phishnchips_region') || 'US';
    document.getElementById('regionValue').textContent = region;

    // Get pending reports
    chrome.runtime.sendMessage({ action: 'getStats' }, (response) => {
      if (response) {
        document.getElementById('pendingValue').textContent = response.pendingReports || 0;
      }
    });
  } catch (error) {
    console.error('Error loading stats:', error);
  }
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
  // Report button - calls API directly from popup
  document.getElementById('reportBtn').addEventListener('click', async () => {
    if (!currentAnalysis) {
      console.warn('No analysis available to report');
      return;
    }

    const btn = document.getElementById('reportBtn');
    btn.disabled = true;
    btn.textContent = 'Reporting...';

    // Call API directly from popup
    await reportDirectlyToAPI(btn);
  });

  // Refresh button
  document.getElementById('refreshBtn').addEventListener('click', () => {
    document.getElementById('loading').style.display = 'block';
    document.getElementById('content').style.display = 'none';
    currentAnalysis = null;
    loadCurrentTab();
  });
}

/**
 * Report directly to API from popup
 */
async function reportDirectlyToAPI(btn) {
  const API_ENDPOINT = 'http://localhost:8000';
  
  try {
    // Get region from localStorage or default to US
    const region = localStorage.getItem('phishnchips_region') || 'US';
    
    const report = {
      url: currentUrl,
      risk_score: parseFloat(currentAnalysis.riskScore.toFixed(3)),
      region: region,
      timestamp: new Date().toISOString(),
      user_agent: navigator.userAgent,
      reported_by: 'browser-extension',
      metadata: { manualReport: true }
    };

    console.log('Sending report to API:', `${API_ENDPOINT}/report`);
    console.log('Report data:', report);

    const response = await fetch(`${API_ENDPOINT}/report`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(report)
    });

    console.log('API response status:', response.status);

    if (!response.ok) {
      const errorText = await response.text();
      console.error('API error response:', errorText);
      throw new Error(`API returned ${response.status}: ${errorText.substring(0, 50)}`);
    }

    const result = await response.json();
    console.log('Report successful:', result);
    
    btn.textContent = 'Reported ✓';
    btn.className = 'btn btn-primary status-safe';
    setTimeout(() => {
      btn.textContent = 'Report Threat';
      btn.className = 'btn btn-primary';
      btn.disabled = false;
    }, 3000);
    
    return result;
  } catch (error) {
    console.error('API call failed:', error);
    btn.textContent = 'Failed: ' + error.message.substring(0, 30);
    btn.className = 'btn btn-primary status-danger';
    btn.disabled = false;
    setTimeout(() => {
      btn.textContent = 'Report Threat';
      btn.className = 'btn btn-primary';
    }, 5000);
    throw error;
  }
}

/**
 * Calculate risk score locally (fallback if background script fails)
 */
function calculateRiskScoreLocal(url) {
  try {
    const urlObj = new URL(url);
    let riskScore = 0.0;
    const features = {
      hasHTTPS: urlObj.protocol === 'https:',
      isIPAddress: false,
      hasSuspiciousKeyword: false,
      hasSuspiciousTLD: false,
      hasExcessiveSubdomains: false,
      isUrlShortener: false,
      hasAtSymbol: false,
      hasUnusualPort: false
    };

    if (!features.hasHTTPS) riskScore += 0.2;
    
    const hostname = urlObj.hostname.toLowerCase();
    const ipPattern = /^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$/;
    if (ipPattern.test(hostname)) {
      features.isIPAddress = true;
      riskScore += 0.3;
    }

    const suspiciousKeywords = ['login', 'verify', 'account', 'suspended'];
    if (suspiciousKeywords.some(kw => url.toLowerCase().includes(kw))) {
      features.hasSuspiciousKeyword = true;
      riskScore += 0.15;
    }

    const suspiciousTLDs = ['.tk', '.ml', '.ga', '.cf'];
    if (suspiciousTLDs.some(tld => hostname.endsWith(tld))) {
      features.hasSuspiciousTLD = true;
      riskScore += 0.25;
    }

    riskScore = Math.min(riskScore, 1.0);
    return { riskScore, features };
  } catch (error) {
    console.error('Error calculating risk score:', error);
    return { riskScore: 0.0, features: {} };
  }
}

/**
 * Show error message
 */
function showMessage(message) {
  document.getElementById('loading').innerHTML = `<p>${message}</p>`;
  document.getElementById('content').style.display = 'none';
}


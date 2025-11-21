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
      chrome.runtime.sendMessage(
        { action: 'analyzeUrl', url: currentUrl },
        (response) => {
          if (response) {
            currentAnalysis = {
              url: currentUrl,
              riskScore: response.riskScore,
              features: response.features,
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
    statusBadge.textContent = '✓ Safe';
  } else if (riskScore < 0.7) {
    statusBadge.className = 'status-badge status-warning';
    statusBadge.textContent = '⚠ Warning';
  } else {
    statusBadge.className = 'status-badge status-danger';
    statusBadge.textContent = '⛔ Dangerous';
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
      icon.textContent = isGood ? '✓' : '✗';
      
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
  // Report button
  document.getElementById('reportBtn').addEventListener('click', async () => {
    if (!currentAnalysis) return;

    const btn = document.getElementById('reportBtn');
    btn.disabled = true;
    btn.textContent = 'Reporting...';

    try {
      chrome.runtime.sendMessage(
        {
          action: 'reportUrl',
          url: currentUrl,
          riskScore: currentAnalysis.riskScore
        },
        (response) => {
          if (response && response.success) {
            btn.textContent = '✓ Reported';
            btn.className = 'btn btn-primary status-safe';
            setTimeout(() => {
              btn.textContent = 'Report Threat';
              btn.className = 'btn btn-primary';
              btn.disabled = false;
            }, 2000);
          } else {
            btn.textContent = 'Report Failed';
            btn.disabled = false;
            setTimeout(() => {
              btn.textContent = 'Report Threat';
            }, 2000);
          }
        }
      );
    } catch (error) {
      console.error('Error reporting:', error);
      btn.textContent = 'Report Threat';
      btn.disabled = false;
    }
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
 * Show error message
 */
function showMessage(message) {
  document.getElementById('loading').innerHTML = `<p>${message}</p>`;
}


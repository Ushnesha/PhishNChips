/**
 * PhishNChips Browser Extension - ML Version
 * Sends URL without risk_score - Elasticsearch ML calculates it
 */

const API_ENDPOINT = 'http://localhost:8000';

// Store for analyzed URLs
const analyzedURLs = new Map();

/**
 * NO RISK CALCULATION - Just collect URL data
 * ML model in Elasticsearch will calculate risk
 */
function collectURLData(url) {
  try {
    const urlObj = new URL(url);
    
    return {
      url: url,
      // NO risk_score here - ML will add it!
      domain: urlObj.hostname,
      protocol: urlObj.protocol,
      path: urlObj.pathname
    };
  } catch (error) {
    console.error('Error collecting URL data:', error);
    return null;
  }
}

/**
 * Determine geographic region
 */
function getRegion() {
  const storedRegion = localStorage.getItem('phishnchips_region');
  if (storedRegion) {
    return storedRegion;
  }
  return 'US'; // Default
}

/**
 * Send URL to backend (without risk_score)
 * ML pipeline will calculate it
 */
async function reportThreat(url, metadata = {}) {
  try {
    const report = {
      url: url,
      // NO risk_score - ML will calculate!
      region: getRegion(),
      timestamp: new Date().toISOString(),
      user_agent: navigator.userAgent,
      reported_by: 'browser-extension',
      metadata: metadata
    };

    const response = await fetch(`${API_ENDPOINT}/report`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(report)
    });

    if (!response.ok) {
      throw new Error(`API returned ${response.status}`);
    }

    const result = await response.json();
    console.log('Threat reported successfully:', result);
    console.log('ML-calculated risk_score:', result.risk_score);
    
    // Update badge based on ML-calculated score
    if (result.risk_score >= 0.7) {
      chrome.action.setBadgeText({ text: '!' });
      chrome.action.setBadgeBackgroundColor({ color: '#ff0000' });
    }
    
    return result;
  } catch (error) {
    console.error('Error reporting threat:', error);
  }
}

/**
 * Analyze URL when navigation completes
 */
chrome.webNavigation.onCompleted.addListener(async (details) => {
  if (details.frameId !== 0) return;
  
  const url = details.url;
  
  // Skip chrome:// URLs
  if (url.startsWith('chrome://') || url.startsWith('chrome-extension://')) {
    return;
  }

  // Skip if already analyzed recently
  const lastAnalyzed = analyzedURLs.get(url);
  if (lastAnalyzed && (Date.now() - lastAnalyzed) < 300000) {
    return;
  }

  // Collect URL data (no risk scoring)
  const urlData = collectURLData(url);
  if (!urlData) return;
  
  analyzedURLs.set(url, Date.now());

  // Store for popup (without risk_score yet)
  await chrome.storage.local.set({
    [`analysis_${details.tabId}`]: {
      url,
      timestamp: Date.now(),
      ml_pending: true
    }
  });

  // Send to API - ML will calculate risk
  const result = await reportThreat(url, { autoDetected: true });
  
  // Update storage with ML result
  if (result && result.risk_score) {
    await chrome.storage.local.set({
      [`analysis_${details.tabId}`]: {
        url,
        riskScore: result.risk_score,
        timestamp: Date.now(),
        ml_processed: true
      }
    });
    
    // Show notification if high risk
    if (result.risk_score >= 0.7) {
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon48.png',
        title: 'PhishNChips ML Alert',
        message: `Suspicious website detected! ML Risk score: ${(result.risk_score * 100).toFixed(0)}%`,
        priority: 2
      });
    }
  }
});

/**
 * Handle manual reports from popup
 */
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'reportUrl') {
    reportThreat(message.url, { manualReport: true })
      .then(result => sendResponse({ success: true, result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }
});

console.log('PhishNChips ML background service worker initialized');


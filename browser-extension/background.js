/**
 * PhishNChips Browser Extension - Background Service Worker
 * Handles URL analysis and reporting to the distributed backend
 */

const API_ENDPOINT = 'http://localhost:8000';
const THREAT_THRESHOLD = 0.7;

// Heuristic patterns for phishing detection
const SUSPICIOUS_PATTERNS = {
  // Common phishing indicators
  suspiciousKeywords: [
    'login', 'signin', 'verify', 'account', 'suspended', 'confirm',
    'update', 'secure', 'banking', 'paypal', 'apple-id', 'amazon',
    'password-reset', 'credentials', 'urgent', 'alert'
  ],
  suspiciousTLDs: [
    '.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work',
    '.date', '.racing', '.download', '.loan', '.win'
  ],
  ipAddressPattern: /^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$/,
  excessiveSubdomains: /^([a-z0-9-]+\.){4,}/i,
  urlShorteners: ['bit.ly', 'tinyurl.com', 'goo.gl', 't.co', 'ow.ly']
};

// Store for analyzed URLs to avoid duplicate processing
const analyzedURLs = new Map();

/**
 * Calculate risk score locally using heuristic analysis (fallback)
 */
function calculateRiskScoreLocal(url) {
  try {
    const urlObj = new URL(url);
    let riskScore = 0.0;
    const features = {
      hasHTTPS: false,
      hasSuspiciousKeyword: false,
      hasSuspiciousTLD: false,
      isIPAddress: false,
      hasExcessiveSubdomains: false,
      isUrlShortener: false,
      hasAtSymbol: false,
      hasUnusualPort: false,
      domainLength: 0
    };

    // Check for HTTPS
    features.hasHTTPS = urlObj.protocol === 'https:';
    if (!features.hasHTTPS) {
      riskScore += 0.2;
    }

    const hostname = urlObj.hostname.toLowerCase();
    features.domainLength = hostname.length;

    // Check for IP address instead of domain
    if (SUSPICIOUS_PATTERNS.ipAddressPattern.test(hostname)) {
      features.isIPAddress = true;
      riskScore += 0.3;
    }

    // Check for suspicious keywords in URL
    const fullUrl = url.toLowerCase();
    const hasKeyword = SUSPICIOUS_PATTERNS.suspiciousKeywords.some(
      keyword => fullUrl.includes(keyword)
    );
    if (hasKeyword) {
      features.hasSuspiciousKeyword = true;
      riskScore += 0.15;
    }

    // Check for suspicious TLDs
    const hasSuspiciousTLD = SUSPICIOUS_PATTERNS.suspiciousTLDs.some(
      tld => hostname.endsWith(tld)
    );
    if (hasSuspiciousTLD) {
      features.hasSuspiciousTLD = true;
      riskScore += 0.25;
    }

    // Check for excessive subdomains
    if (SUSPICIOUS_PATTERNS.excessiveSubdomains.test(hostname)) {
      features.hasExcessiveSubdomains = true;
      riskScore += 0.2;
    }

    // Check for URL shorteners
    const isShortener = SUSPICIOUS_PATTERNS.urlShorteners.some(
      shortener => hostname.includes(shortener)
    );
    if (isShortener) {
      features.isUrlShortener = true;
      riskScore += 0.15;
    }

    // Check for @ symbol (often used to obscure real domain)
    if (url.includes('@')) {
      features.hasAtSymbol = true;
      riskScore += 0.25;
    }

    // Check for unusual ports
    if (urlObj.port && !['80', '443', ''].includes(urlObj.port)) {
      features.hasUnusualPort = true;
      riskScore += 0.1;
    }

    // Check for very long domain names
    if (features.domainLength > 50) {
      riskScore += 0.15;
    }

    // Normalize risk score to be between 0 and 1
    riskScore = Math.min(riskScore, 1.0);

    return { riskScore, features, source: 'local' };
  } catch (error) {
    console.error('Error calculating risk score locally:', error);
    return { riskScore: 0.0, features: {}, source: 'local' };
  }
}

/**
 * Calculate risk score using hybrid approach: try backend API first, fallback to local
 * This allows using the ML model when available while maintaining offline capability
 */
async function calculateRiskScore(url) {
  // Try backend API first (with timeout)
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 2000); // 2 second timeout
    
    const response = await fetch(
      `${API_ENDPOINT}/analyze?url=${encodeURIComponent(url)}&use_ml=true`,
      {
        method: 'GET',
        signal: controller.signal,
        headers: {
          'Content-Type': 'application/json'
        }
      }
    );
    
    clearTimeout(timeoutId);
    
    if (response.ok) {
      const data = await response.json();
      console.log(`Risk score from backend (${data.method}):`, data.risk_score);
      return {
        riskScore: data.risk_score,
        features: data.features || {},
        source: `backend-${data.method}`
      };
    } else {
      console.warn(`Backend API returned ${response.status}, falling back to local calculation`);
    }
  } catch (error) {
    // Backend unavailable or timeout - use local calculation
    if (error.name === 'AbortError') {
      console.log('Backend API timeout, using local calculation');
    } else {
      console.log('Backend unavailable, using local calculation:', error.message);
    }
  }
  
  // Fallback to local calculation
  return calculateRiskScoreLocal(url);
}

/**
 * Determine geographic region (simplified for demo)
 */
function getRegion() {
  // In a real implementation, this would use geolocation API
  // For demo purposes, we'll randomly assign or use a config
  const regions = ['US', 'EU', 'ASIA'];
  const storedRegion = localStorage.getItem('phishnchips_region');
  
  if (storedRegion) {
    return storedRegion;
  }
  
  // Default to US for demo
  return 'US';
}

/**
 * Send phishing report to backend API
 */
async function reportThreat(url, riskScore, metadata = {}) {
  try {
    const report = {
      url: url,
      risk_score: parseFloat(riskScore.toFixed(3)),
      region: getRegion(),
      timestamp: new Date().toISOString(),
      user_agent: navigator.userAgent,
      reported_by: 'browser-extension',
      metadata: metadata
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
      throw new Error(`API returned ${response.status}: ${errorText}`);
    }

    const result = await response.json();
    console.log('Threat reported successfully:', result);
    
    // Update badge if high risk
    if (riskScore >= THREAT_THRESHOLD) {
      chrome.action.setBadgeText({ text: '!' });
      chrome.action.setBadgeBackgroundColor({ color: '#ff0000' });
    }
    
    return result;
  } catch (error) {
    console.error('Error reporting threat:', error);
    console.error('Error details:', {
      message: error.message,
      stack: error.stack,
      url: url,
      apiEndpoint: API_ENDPOINT
    });
    
    // Store locally if API is unavailable
    try {
      const data = await chrome.storage.local.get('pendingReports');
      const pendingReports = data.pendingReports || [];
      pendingReports.push({ url, riskScore, timestamp: Date.now(), error: error.message });
      await chrome.storage.local.set({ pendingReports });
      console.log('Report stored locally for retry');
    } catch (storageError) {
      console.error('Error storing pending report:', storageError);
    }
    
    // Re-throw error so caller knows it failed
    throw error;
  }
}

/**
 * Analyze URL when navigation completes
 */
chrome.webNavigation.onCompleted.addListener(async (details) => {
  // Only analyze main frame (not iframes)
  if (details.frameId !== 0) {
    return;
  }

  const url = details.url;
  
  // Skip chrome:// and extension URLs
  if (url.startsWith('chrome://') || url.startsWith('chrome-extension://')) {
    return;
  }

  // Skip if already analyzed recently
  const lastAnalyzed = analyzedURLs.get(url);
  if (lastAnalyzed && (Date.now() - lastAnalyzed) < 300000) { // 5 minutes
    return;
  }

  // Analyze the URL (async)
  calculateRiskScore(url).then(({ riskScore, features }) => {
    analyzedURLs.set(url, Date.now());

    // Store analysis result
    chrome.storage.local.set({
      [`analysis_${details.tabId}`]: {
        url,
        riskScore,
        features,
        timestamp: Date.now()
      }
    });

    // Report if risk score exceeds threshold
    if (riskScore >= THREAT_THRESHOLD) {
      reportThreat(url, riskScore, { features, autoDetected: true })
        .catch(error => console.error('Error reporting threat:', error));
      
      // Show notification
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon48.png',
        title: 'PhishNChips Alert',
        message: `Suspicious website detected! Risk score: ${(riskScore * 100).toFixed(0)}%`,
        priority: 2
      });
    }
  }).catch(error => {
    console.error('Error in URL analysis:', error);
  });
});

/**
 * Handle manual reports from popup
 */
// Ensure service worker stays active
chrome.runtime.onInstalled.addListener(() => {
  console.log('PhishNChips service worker installed');
});

// Keep service worker alive
chrome.runtime.onStartup.addListener(() => {
  console.log('PhishNChips service worker started');
});

// Message listener - must be registered immediately
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log('Message received:', message.action);
  
  try {
    if (message.action === 'analyzeUrl') {
      console.log('Analyzing URL:', message.url);
      // Use async calculateRiskScore
      calculateRiskScore(message.url)
        .then(({ riskScore, features, source }) => {
          console.log(`Risk score calculated (${source}):`, riskScore);
          sendResponse({ riskScore, features, source });
        })
        .catch(error => {
          console.error('Error calculating risk score:', error);
          sendResponse({ error: error.message });
        });
      return true; // Indicate we will send a response
    } else if (message.action === 'reportUrl') {
      reportThreat(message.url, message.riskScore, { manualReport: true })
        .then(result => sendResponse({ success: true, result }))
        .catch(error => sendResponse({ success: false, error: error.message }));
      return true; // Keep channel open for async response
    } else if (message.action === 'getStats') {
      chrome.storage.local.get(['pendingReports']).then(data => {
        sendResponse({
          pendingReports: data.pendingReports ? data.pendingReports.length : 0
        });
      });
      return true; // Keep channel open for async response
    } else if (message.action === 'ping') {
      // Keep-alive ping
      sendResponse({ status: 'alive' });
      return true;
    }
  } catch (error) {
    console.error('Error handling message:', error);
    sendResponse({ error: error.message });
    return true;
  }
  
  // If no action matched, return false to indicate no response
  return false;
});

/**
 * Retry pending reports periodically
 */
chrome.alarms.create('retryPendingReports', { periodInMinutes: 5 });

chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name === 'retryPendingReports') {
    const data = await chrome.storage.local.get('pendingReports');
    const pendingReports = data.pendingReports || [];
    
    if (pendingReports.length > 0) {
      console.log(`Retrying ${pendingReports.length} pending reports...`);
      
      const stillPending = [];
      for (const report of pendingReports) {
        try {
          await reportThreat(report.url, report.riskScore, { retried: true });
        } catch (error) {
          stillPending.push(report);
        }
      }
      
      await chrome.storage.local.set({ pendingReports: stillPending });
    }
  }
});

console.log('PhishNChips background service worker initialized');


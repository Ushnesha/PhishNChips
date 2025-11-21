/**
 * PhishNChips Browser Extension - Content Script
 * Runs in the context of web pages to collect additional signals
 */

// Monitor for suspicious behaviors on the page
(function() {
  'use strict';

  // Check for login forms on non-HTTPS pages
  function checkForInsecureForms() {
    if (window.location.protocol !== 'https:') {
      const forms = document.querySelectorAll('form');
      const loginForms = Array.from(forms).filter(form => {
        const inputs = form.querySelectorAll('input[type="password"]');
        return inputs.length > 0;
      });

      if (loginForms.length > 0) {
        console.warn('[PhishNChips] Warning: Login form detected on non-HTTPS page');
        return true;
      }
    }
    return false;
  }

  // Check for suspicious JavaScript behaviors
  function checkForSuspiciousScripts() {
    // Look for inline scripts that might be trying to steal credentials
    const scripts = document.querySelectorAll('script');
    let suspiciousCount = 0;

    scripts.forEach(script => {
      const content = script.textContent.toLowerCase();
      const suspiciousPatterns = [
        'password',
        'creditcard',
        'ssn',
        'document.cookie',
        'localstorage',
        'btoa(',
        'atob('
      ];

      const matches = suspiciousPatterns.filter(pattern => content.includes(pattern));
      if (matches.length >= 2) {
        suspiciousCount++;
      }
    });

    return suspiciousCount > 0;
  }

  // Collect page metadata
  function collectPageMetadata() {
    const metadata = {
      title: document.title,
      hasLoginForm: checkForInsecureForms(),
      hasSuspiciousScripts: checkForSuspiciousScripts(),
      formCount: document.querySelectorAll('form').length,
      linkCount: document.querySelectorAll('a').length,
      imageCount: document.querySelectorAll('img').length,
      externalLinkCount: Array.from(document.querySelectorAll('a')).filter(a => {
        try {
          return a.hostname && a.hostname !== window.location.hostname;
        } catch (e) {
          return false;
        }
      }).length,
      timestamp: new Date().toISOString()
    };

    return metadata;
  }

  // Listen for messages from background script
  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'getPageMetadata') {
      const metadata = collectPageMetadata();
      sendResponse(metadata);
    }
  });

  // Perform initial check
  window.addEventListener('load', () => {
    const metadata = collectPageMetadata();
    
    // If suspicious indicators found, notify background script
    if (metadata.hasLoginForm || metadata.hasSuspiciousScripts) {
      chrome.runtime.sendMessage({
        action: 'suspiciousPageDetected',
        url: window.location.href,
        metadata: metadata
      });
    }
  });

})();


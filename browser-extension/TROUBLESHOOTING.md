# Troubleshooting: Report Threat Button Not Working

If the "Report Threat" button is not sending URLs to the backend, follow these steps:

## Step 1: Verify API is Running

1. **Check if API is running:**
   ```bash
   curl http://localhost:8000/health
   ```
   
   Expected response:
   ```json
   {"status": "healthy"}
   ```

2. **If API is not running, start it:**
   ```bash
   cd PhishNChips
   python3 -m uvicorn backend.main_cloud_ready:app --reload --port 8000
   ```

## Step 2: Check Browser Console

1. **Open extension popup inspector:**
   - Right-click the extension icon
   - Select "Inspect popup"
   - Go to the Console tab

2. **Click "Report Threat" button**
   - Look for error messages in the console
   - Common errors:
     - `Failed to fetch` - API not reachable
     - `CORS error` - CORS configuration issue
     - `Network error` - Connection refused

## Step 3: Check Background Service Worker

1. **Open service worker console:**
   - Go to `chrome://extensions/`
   - Find "PhishNChips - Phishing Detector"
   - Click "Inspect views: service worker"
   - Go to Console tab

2. **Look for errors:**
   - Check if `reportThreat` function is being called
   - Check for API endpoint errors
   - Check for network errors

## Step 4: Test API Endpoint Directly

1. **Test with curl:**
   ```bash
   curl -X POST "http://localhost:8000/report" \
     -H "Content-Type: application/json" \
     -d '{
       "url": "http://test-phishing-url.example.com",
       "risk_score": 0.75,
       "region": "US",
       "reported_by": "browser-extension"
     }'
   ```

2. **Expected response:**
   ```json
   {
     "status": "success",
     "message": "Report indexed successfully",
     "id": "...",
     "index": "phish-us"
   }
   ```

## Step 5: Check API Endpoint Configuration

1. **Verify API endpoint in background.js:**
   - Open `browser-extension/background.js`
   - Check line 6: `const API_ENDPOINT = 'http://localhost:8000';`
   - Make sure it matches your API URL

2. **If API is on different host/port:**
   - Update `API_ENDPOINT` in `background.js`
   - Reload the extension

## Step 6: Check CORS Configuration

1. **Verify CORS allows browser extensions:**
   - Browser extensions use `chrome-extension://` origin
   - Default CORS config should allow all origins (`*`)
   - Check `backend/config_cloud.py` line 104

2. **If CORS is restricted:**
   - Set `CORS_ORIGINS=*` in `.env` file
   - Or add `chrome-extension://*` to allowed origins

## Step 7: Check Network Tab

1. **Open browser DevTools:**
   - Press F12
   - Go to Network tab
   - Click "Report Threat" button
   - Look for request to `http://localhost:8000/report`

2. **Check request details:**
   - Status code (should be 200 or 201)
   - Request payload
   - Response body
   - Error messages

## Step 8: Verify Elasticsearch Connection

1. **Check if API can connect to Elasticsearch:**
   - Look at API logs when starting
   - Should see: `Connected to Elasticsearch`
   - If not, check `.env` file for ES credentials

## Common Issues and Solutions

### Issue: "Failed to fetch" Error

**Cause:** API is not running or not reachable

**Solution:**
1. Start the API: `python3 -m uvicorn backend.main_cloud_ready:app --reload --port 8000`
2. Check firewall settings
3. Verify `localhost:8000` is accessible

### Issue: CORS Error

**Cause:** CORS not configured for browser extensions

**Solution:**
1. Check `backend/config_cloud.py` - should have `CORS_ORIGINS='*'`
2. Restart API after changing CORS config

### Issue: "Network error" or "Connection refused"

**Cause:** API endpoint URL is incorrect

**Solution:**
1. Verify API is running on correct port
2. Update `API_ENDPOINT` in `background.js` if needed
3. Reload extension

### Issue: Button shows "Reported" but data not in ES

**Cause:** API received request but failed to index

**Solution:**
1. Check API logs for errors
2. Verify Elasticsearch connection
3. Check API response in Network tab

### Issue: Button stays on "Reporting..." forever

**Cause:** Background script not responding

**Solution:**
1. Reload extension in `chrome://extensions/`
2. Check service worker console for errors
3. Check if background script is active

## Testing the Fix

After fixing issues:

1. **Reload the extension:**
   - Go to `chrome://extensions/`
   - Click reload icon on PhishNChips extension

2. **Test with a suspicious URL:**
   - Visit: `http://login-verify-account.tk/secure`
   - Click extension icon
   - Click "Report Threat"
   - Should see "Reported ✓" message

3. **Verify in Elasticsearch:**
   ```bash
   curl "http://localhost:8000/search?q=url:login-verify-account.tk" | jq
   ```

## Debug Mode

To enable detailed logging:

1. **Open service worker console** (see Step 3)
2. **Check console logs** - should see:
   - `Sending report to API: http://localhost:8000/report`
   - `Report data: {...}`
   - `API response status: 201`
   - `Threat reported successfully: {...}`

3. **If errors appear:**
   - Copy the error message
   - Check the troubleshooting steps above

## Still Not Working?

1. **Check all console logs** (popup + service worker)
2. **Verify API is accessible** from browser:
   - Open: `http://localhost:8000/docs`
   - Should see Swagger UI
3. **Test API endpoint directly** (see Step 4)
4. **Check extension permissions** in `manifest.json`
5. **Verify all files are saved** and extension is reloaded


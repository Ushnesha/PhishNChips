# How to Create Browser Extension Icons

You need 4 icon files in different sizes for the browser extension. Here are several methods:

## Method 1: Using the Python Script (Easiest)

A script is available to automatically generate placeholder icons:

```bash
# From the project root
cd PhishNChips
python3 scripts/generate_icons.py
```

**Requirements:**
- Python 3
- Pillow library: `pip install Pillow`

This will create:
- `browser-extension/icons/icon16.png`
- `browser-extension/icons/icon32.png`
- `browser-extension/icons/icon48.png`
- `browser-extension/icons/icon128.png`

## Method 2: Using Online Tools

### Option A: Favicon Generator
1. Go to https://www.favicon-generator.org/ or https://realfavicongenerator.net/
2. Upload a single image (at least 128x128 pixels)
3. Download the generated icons
4. Rename and place them in `browser-extension/icons/`:
   - `icon16.png`
   - `icon32.png`
   - `icon48.png`
   - `icon128.png`

### Option B: Image Resizer
1. Create or find a security/shield-themed image (PNG format)
2. Use an online resizer like https://www.iloveimg.com/resize-image
3. Resize to each size: 16x16, 32x32, 48x48, 128x128
4. Save each as `icon16.png`, `icon32.png`, etc.
5. Place all files in `browser-extension/icons/`

## Method 3: Using Image Editing Software

### GIMP (Free)
1. Open GIMP
2. Create a new image (128x128 pixels)
3. Design your icon (shield, lock, security symbol)
4. Export as PNG
5. Resize to each size: Image → Scale Image
6. Save each size as `icon16.png`, `icon32.png`, `icon48.png`, `icon128.png`

### Photoshop
1. Create a 128x128px document
2. Design your icon
3. Export for Web → PNG-24
4. Use Image → Image Size to resize for each size
5. Save each as the appropriate filename

### Canva (Online)
1. Go to https://www.canva.com/
2. Create a custom size: 128x128 pixels
3. Design your icon
4. Download as PNG
5. Use Canva's resize feature or another tool to create smaller sizes

## Method 4: Using Command Line (ImageMagick)

If you have ImageMagick installed:

```bash
# Create icons directory
mkdir -p browser-extension/icons

# Create a simple colored square icon (replace with your image)
convert -size 128x128 xc:"#667eea" \
  -draw "polygon 64,16 112,40 112,88 64,112 16,88 16,40" \
  browser-extension/icons/icon128.png

# Resize to other sizes
convert browser-extension/icons/icon128.png -resize 48x48 browser-extension/icons/icon48.png
convert browser-extension/icons/icon128.png -resize 32x32 browser-extension/icons/icon32.png
convert browser-extension/icons/icon128.png -resize 16x16 browser-extension/icons/icon16.png
```

## Method 5: Simple Placeholder Icons (Quick Test)

If you just need placeholder icons for testing, you can create simple colored squares:

### Using Python (without Pillow):
```python
# create_simple_icons.py
import base64
from pathlib import Path

# Simple 1x1 pixel PNG (transparent)
# This is a minimal PNG that will be scaled by the browser
png_data = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
)

icons_dir = Path('browser-extension/icons')
icons_dir.mkdir(exist_ok=True)

for size in [16, 32, 48, 128]:
    # Create a simple colored square
    # In a real scenario, you'd use PIL to create proper icons
    with open(icons_dir / f'icon{size}.png', 'wb') as f:
        f.write(png_data)
    
print("Placeholder icons created (will need proper images)")
```

## Recommended Approach

**For Development/Testing:**
- Use Method 1 (Python script) - fastest and easiest

**For Production:**
- Use Method 2 or 3 to create professional icons
- Design a shield or security-themed icon
- Use consistent branding colors (purple #667eea from the extension design)

## Icon Design Tips

1. **Keep it simple**: Icons are small, especially at 16x16
2. **Use high contrast**: Icons should be visible on light and dark backgrounds
3. **Test at all sizes**: Make sure your icon is recognizable at 16x16
4. **Use transparent background**: PNG format with alpha channel
5. **Theme**: Security, shield, lock, or phishing protection symbol

## Quick Start (Fastest)

Run this from the project root:

```bash
# Install Pillow if needed
pip3 install Pillow

# Generate icons
python3 PhishNChips/scripts/generate_icons.py

# Verify icons were created
ls -la PhishNChips/browser-extension/icons/
```

You should see:
- icon16.png
- icon32.png
- icon48.png
- icon128.png

## Verification

After creating icons, verify they work:

1. Load the extension in Chrome (`chrome://extensions/`)
2. Check that the extension icon appears in the toolbar
3. Click the icon to see if the popup works

If icons are missing or broken, Chrome will show a default puzzle piece icon.


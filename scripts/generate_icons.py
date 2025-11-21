#!/usr/bin/env python3
"""
Generate placeholder icons for the browser extension
Requires PIL/Pillow: pip install Pillow
"""
try:
    from PIL import Image, ImageDraw, ImageFont
    import os
except ImportError:
    print("Error: This script requires Pillow")
    print("Install with: pip install Pillow")
    exit(1)


def create_icon(size, output_path):
    """Create a simple shield icon"""
    # Create image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Colors
    bg_color = (102, 126, 234, 255)  # Purple from the design
    border_color = (255, 255, 255, 255)
    
    # Calculate shield shape
    margin = size // 8
    width = size - 2 * margin
    height = size - 2 * margin
    
    # Draw shield background
    points = [
        (size // 2, margin),  # Top center
        (size - margin, margin + height // 4),  # Top right
        (size - margin, margin + height * 2 // 3),  # Bottom right
        (size // 2, size - margin),  # Bottom center
        (margin, margin + height * 2 // 3),  # Bottom left
        (margin, margin + height // 4),  # Top left
    ]
    
    draw.polygon(points, fill=bg_color, outline=border_color, width=max(1, size//32))
    
    # Draw checkmark (for phishing protection)
    check_width = width // 2
    check_x = size // 2 - check_width // 4
    check_y = size // 2
    
    check_points = [
        (check_x, check_y),
        (check_x + check_width // 3, check_y + check_width // 3),
        (check_x + check_width, check_y - check_width // 4)
    ]
    
    draw.line(check_points, fill=border_color, width=max(2, size//16), joint='curve')
    
    # Save
    img.save(output_path, 'PNG')
    print(f"Created: {output_path}")


def main():
    # Determine the icons directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    icons_dir = os.path.join(script_dir, '..', 'browser-extension', 'icons')
    
    # Create icons directory if it doesn't exist
    os.makedirs(icons_dir, exist_ok=True)
    
    # Generate icons in different sizes
    sizes = [16, 32, 48, 128]
    
    print("Generating browser extension icons...")
    for size in sizes:
        output_path = os.path.join(icons_dir, f'icon{size}.png')
        create_icon(size, output_path)
    
    print("\nAll icons generated successfully!")
    print(f"Icons saved to: {icons_dir}")


if __name__ == '__main__':
    main()


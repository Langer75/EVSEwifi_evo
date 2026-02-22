#!/usr/bin/env python3
"""
Generate websrc.h from files in websrc/ directory
Compresses files with gzip and converts them to C arrays
"""

import gzip
import os
from datetime import datetime

# Map of file paths to C variable names
FILE_MAPPINGS = {
    'websrc/favicon.ico': 'FAVICON_ICO',
    'websrc/glyph.woff': 'GLYPH_WOFF',
    'websrc/glyph.woff2': 'GLYPH_WOFF2',
    'websrc/index.htm': 'INDEX_HTM',
    'websrc/lang.js': 'LANG_JS',
    'websrc/required.css': 'REQUIRED_CSS',
    'websrc/required.js': 'REQUIRED_JS',
    'websrc/script.js': 'SCRIPT_JS',
    'websrc/status_charging.svg': 'STATUS_CHARGING_SVG',
    'websrc/status_detected.svg': 'STATUS_DETECTED_SVG',
    'websrc/status_ready.svg': 'STATUS_READY_SVG',
}

def gzip_compress_file(filepath):
    """Read file and return gzip compressed data"""
    with open(filepath, 'rb') as f:
        file_data = f.read()
    return gzip.compress(file_data, compresslevel=9)

def bytes_to_c_array(data):
    """Convert bytes to C array format"""
    hex_values = ['0x{:02X}'.format(b) for b in data]
    return ','.join(hex_values)

def generate_websrc_h():
    """Generate websrc.h file"""
    output_path = 'src/websrc.h'
    
    # Start with header
    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    output = f"//last change: {now}\n\n"
    
    # Process each file
    for filepath, var_name in FILE_MAPPINGS.items():
        if not os.path.exists(filepath):
            print(f"Warning: {filepath} not found, skipping...")
            continue
            
        print(f"Processing {filepath}...")
        
        # Compress file
        compressed_data = gzip_compress_file(filepath)
        
        # Generate C array
        c_array = bytes_to_c_array(compressed_data)
        
        # Add to output
        output += f"#define WEBSRC_{var_name}_LEN {len(compressed_data)}\n"
        output += f"const uint8_t WEBSRC_{var_name}[] PROGMEM = {{\n"
        output += c_array
        output += "\n};\n\n"
    
    # Write output file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(output)
    
    print(f"\nSuccessfully generated {output_path}")
    print(f"Total size: {os.path.getsize(output_path)} bytes")

if __name__ == '__main__':
    generate_websrc_h()

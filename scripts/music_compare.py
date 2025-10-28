#!/usr/bin/env python3
"""
Music Library Comparison Tool - Phase 1
Walks two directory trees and generates CSV comparison report

Usage:
    python music_compare.py /path/to/library1 /path/to/library2 output.csv
"""

import os
import sys
import csv
import hashlib
from pathlib import Path
from datetime import datetime
from collections import defaultdict

def get_file_hash(filepath, algorithm='md5'):
    """Generate hash of file contents"""
    hash_func = hashlib.new(algorithm)
    try:
        with open(filepath, 'rb') as f:
            # Read in chunks for memory efficiency with large files
            for chunk in iter(lambda: f.read(8192), b''):
                hash_func.update(chunk)
        return hash_func.hexdigest()
    except Exception as e:
        return f"ERROR: {str(e)}"

def parse_path_components(filepath, root_path):
    """
    Extract path components for artist/album detection
    Returns: (relative_path, level1_artist, level2_album, extra_levels)
    """
    rel_path = os.path.relpath(filepath, root_path)
    parts = Path(rel_path).parts

    level1 = parts[0] if len(parts) > 0 else ""
    level2 = parts[1] if len(parts) > 1 else ""
    extra = parts[2:-1] if len(parts) > 3 else []
    filename = parts[-1] if len(parts) > 0 else ""

    return rel_path, level1, level2, extra, filename

def get_file_info(filepath, root_path, side):
    """
    Extract all basic file information
    Returns dict with file metadata
    """
    try:
        stat = os.stat(filepath)
        rel_path, artist, album, extra, filename = parse_path_components(filepath, root_path)

        return {
            'side': side,
            'relative_path': rel_path,
            'filename': filename,
            'artist_level1': artist,
            'album_level2': album,
            'extra_levels': '|'.join(extra) if extra else '',
            'extension': os.path.splitext(filename)[1].lower(),
            'size_bytes': stat.st_size,
            'size_mb': round(stat.st_size / (1024 * 1024), 2),
            'modified_date': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
            'file_hash': get_file_hash(filepath),
            'full_path': filepath
        }
    except Exception as e:
        return {
            'side': side,
            'relative_path': str(filepath),
            'error': str(e)
        }

def scan_library(root_path, side, extensions=None):
    """
    Walk directory tree and collect file info

    Args:
        root_path: Root directory to scan
        side: 'LEFT' or 'RIGHT' identifier
        extensions: List of file extensions to include (e.g., ['.mp3', '.flac'])

    Returns:
        dict: {relative_path: file_info_dict}
    """
    if extensions is None:
        extensions = ['.mp3', '.flac', '.ogg', '.m4a', '.wma', '.wav']

    files = {}
    print(f"\nScanning {side}: {root_path}")
    count = 0

    for dirpath, dirnames, filenames in os.walk(root_path):
        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext in extensions:
                filepath = os.path.join(dirpath, filename)
                info = get_file_info(filepath, root_path, side)
                files[info['relative_path']] = info
                count += 1
                if count % 100 == 0:
                    print(f"  Scanned {count} files...", end='\r')

    print(f"  Scanned {count} files - COMPLETE")
    return files

def compare_libraries(left_files, right_files):
    """
    Compare two file dictionaries and categorize results

    Returns:
        dict with keys: 'unique_left', 'unique_right', 'both', 'conflicts'
    """
    left_paths = set(left_files.keys())
    right_paths = set(right_files.keys())

    unique_left = left_paths - right_paths
    unique_right = right_paths - left_paths
    both = left_paths & right_paths

    # Analyze files that exist in both
    matches = []
    conflicts = []

    for path in both:
        left = left_files[path]
        right = right_files[path]

        comparison = {
            'relative_path': path,
            'status': '',
            'left_size': left['size_bytes'],
            'right_size': right['size_bytes'],
            'left_hash': left['file_hash'],
            'right_hash': right['file_hash'],
            'left_modified': left['modified_date'],
            'right_modified': right['modified_date'],
            'size_diff': left['size_bytes'] - right['size_bytes'],
            'hash_match': left['file_hash'] == right['file_hash']
        }

        if comparison['hash_match']:
            comparison['status'] = 'IDENTICAL'
            matches.append(comparison)
        else:
            comparison['status'] = 'DIFFERENT'
            conflicts.append(comparison)

    return {
        'unique_left': unique_left,
        'unique_right': unique_right,
        'matches': matches,
        'conflicts': conflicts
    }

def write_csv_report(left_files, right_files, comparison, output_path):
    """Generate CSV report with all findings"""

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)

        # Header
        writer.writerow(['MUSIC LIBRARY COMPARISON REPORT'])
        writer.writerow(['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow([])

        # Summary
        writer.writerow(['SUMMARY'])
        writer.writerow(['Category', 'Count'])
        writer.writerow(['Unique to LEFT', len(comparison['unique_left'])])
        writer.writerow(['Unique to RIGHT', len(comparison['unique_right'])])
        writer.writerow(['Identical (same hash)', len(comparison['matches'])])
        writer.writerow(['Different (same path, different content)', len(comparison['conflicts'])])
        writer.writerow([])

        # Unique to LEFT
        writer.writerow(['UNIQUE TO LEFT'])
        writer.writerow(['Relative Path', 'Artist', 'Album', 'Filename', 'Extension',
                        'Size (MB)', 'Modified Date', 'Hash', 'Extra Levels'])
        for path in sorted(comparison['unique_left']):
            info = left_files[path]
            writer.writerow([
                info['relative_path'],
                info['artist_level1'],
                info['album_level2'],
                info['filename'],
                info['extension'],
                info['size_mb'],
                info['modified_date'],
                info['file_hash'],
                info['extra_levels']
            ])
        writer.writerow([])

        # Unique to RIGHT
        writer.writerow(['UNIQUE TO RIGHT'])
        writer.writerow(['Relative Path', 'Artist', 'Album', 'Filename', 'Extension',
                        'Size (MB)', 'Modified Date', 'Hash', 'Extra Levels'])
        for path in sorted(comparison['unique_right']):
            info = right_files[path]
            writer.writerow([
                info['relative_path'],
                info['artist_level1'],
                info['album_level2'],
                info['filename'],
                info['extension'],
                info['size_mb'],
                info['modified_date'],
                info['file_hash'],
                info['extra_levels']
            ])
        writer.writerow([])

        # Identical files
        writer.writerow(['IDENTICAL FILES (Same Path, Same Hash)'])
        writer.writerow(['Relative Path', 'Size (MB)', 'Hash'])
        for match in sorted(comparison['matches'], key=lambda x: x['relative_path']):
            writer.writerow([
                match['relative_path'],
                round(match['left_size'] / (1024 * 1024), 2),
                match['left_hash']
            ])
        writer.writerow([])

        # Different files (conflicts)
        writer.writerow(['DIFFERENT FILES (Same Path, Different Content)'])
        writer.writerow(['Relative Path', 'Size LEFT (MB)', 'Size RIGHT (MB)',
                        'Size Diff (MB)', 'Hash LEFT', 'Hash RIGHT',
                        'Modified LEFT', 'Modified RIGHT'])
        for conflict in sorted(comparison['conflicts'], key=lambda x: x['relative_path']):
            writer.writerow([
                conflict['relative_path'],
                round(conflict['left_size'] / (1024 * 1024), 2),
                round(conflict['right_size'] / (1024 * 1024), 2),
                round(conflict['size_diff'] / (1024 * 1024), 2),
                conflict['left_hash'],
                conflict['right_hash'],
                conflict['left_modified'],
                conflict['right_modified']
            ])

    print(f"\nReport written to: {output_path}")

def main():
    if len(sys.argv) != 4:
        print("Usage: python music_compare.py <left_library> <right_library> <output.csv>")
        sys.exit(1)

    left_path = sys.argv[1]
    right_path = sys.argv[2]
    output_path = sys.argv[3]

    # Validate paths
    if not os.path.isdir(left_path):
        print(f"Error: Left path not found: {left_path}")
        sys.exit(1)
    if not os.path.isdir(right_path):
        print(f"Error: Right path not found: {right_path}")
        sys.exit(1)

    print("=" * 70)
    print("MUSIC LIBRARY COMPARISON TOOL - Phase 1")
    print("=" * 70)

    # Scan both libraries
    left_files = scan_library(left_path, 'LEFT')
    right_files = scan_library(right_path, 'RIGHT')

    # Compare
    print("\nComparing libraries...")
    comparison = compare_libraries(left_files, right_files)

    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Unique to LEFT:  {len(comparison['unique_left'])}")
    print(f"Unique to RIGHT: {len(comparison['unique_right'])}")
    print(f"Identical:       {len(comparison['matches'])}")
    print(f"Different:       {len(comparison['conflicts'])}")

    # Write report
    write_csv_report(left_files, right_files, comparison, output_path)

    print("\nDone!")

if __name__ == '__main__':
    main()

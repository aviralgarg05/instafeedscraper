#!/usr/bin/env python3
"""
SuperYou Video Downloader
Downloads all video feeds from superyou.in via Lively.li API
"""

import requests
import os
import re
from pathlib import Path
from urllib.parse import urlparse
import json
from datetime import datetime

# Configuration
BRAND_ID = "81cba058b5"
API_URL = f"https://api.lively.li/shoppable-feeds/v3/{BRAND_ID}?limit=50"
OUTPUT_DIR = Path(__file__).parent / "superyou_videos"


def sanitize_filename(name: str) -> str:
    """Sanitize a string to be used as a filename."""
    # Remove or replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', name)
    sanitized = re.sub(r'\s+', '_', sanitized)
    sanitized = sanitized.strip('_')
    return sanitized[:100]  # Limit length


def download_video(url: str, output_path: Path, session: requests.Session) -> bool:
    """Download a video file with progress indication."""
    try:
        response = session.get(url, stream=True, timeout=60)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        print(f"\r  Progress: {progress:.1f}%", end='', flush=True)
        
        print(f"\r  Downloaded: {output_path.name} ({downloaded // 1024} KB)")
        return True
        
    except Exception as e:
        print(f"\r  Error downloading: {e}")
        return False


def fetch_feeds() -> list:
    """Fetch video feed data from Lively.li API."""
    print(f"Fetching feeds from API...")
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()
    
    data = response.json()
    feeds = data.get('data', {}).get('feeds', [])
    print(f"Found {len(feeds)} video feeds")
    return feeds


def main():
    print("=" * 60)
    print("SuperYou Video Downloader")
    print("=" * 60)
    print()
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {OUTPUT_DIR}")
    print()
    
    # Fetch feeds
    feeds = fetch_feeds()
    
    if not feeds:
        print("No feeds found!")
        return
    
    # Create session for connection pooling
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    })
    
    # Track downloads
    successful = 0
    failed = 0
    skipped = 0
    downloaded_urls = set()
    
    # Save metadata
    metadata = []
    
    print()
    print("Downloading videos...")
    print("-" * 60)
    
    for i, feed in enumerate(feeds, 1):
        name = feed.get('name', f'video_{i}')
        streaming_url = feed.get('streaming_url', '')
        
        if not streaming_url:
            print(f"{i}. {name} - No streaming URL, skipping")
            skipped += 1
            continue
        
        # Skip duplicates
        if streaming_url in downloaded_urls:
            print(f"{i}. {name} - Duplicate URL, skipping")
            skipped += 1
            continue
        
        downloaded_urls.add(streaming_url)
        
        # Get product info
        products = feed.get('product_info', [])
        product_names = [p.get('product', '') for p in products]
        
        # Generate filename
        ext = Path(urlparse(streaming_url).path).suffix or '.mp4'
        safe_name = sanitize_filename(name)
        filename = f"{i:02d}_{safe_name}{ext}"
        output_path = OUTPUT_DIR / filename
        
        # Skip if already exists
        if output_path.exists():
            print(f"{i}. {name} - Already exists, skipping")
            skipped += 1
            metadata.append({
                'index': i,
                'name': name,
                'filename': filename,
                'url': streaming_url,
                'products': product_names,
                'status': 'exists'
            })
            continue
        
        print(f"{i}. Downloading: {name}")
        print(f"   URL: {streaming_url[:80]}...")
        
        if download_video(streaming_url, output_path, session):
            successful += 1
            metadata.append({
                'index': i,
                'name': name,
                'filename': filename,
                'url': streaming_url,
                'products': product_names,
                'status': 'downloaded'
            })
        else:
            failed += 1
            metadata.append({
                'index': i,
                'name': name,
                'filename': filename,
                'url': streaming_url,
                'products': product_names,
                'status': 'failed'
            })
    
    # Save metadata
    metadata_path = OUTPUT_DIR / 'metadata.json'
    with open(metadata_path, 'w') as f:
        json.dump({
            'source': 'superyou.in',
            'brand_id': BRAND_ID,
            'downloaded_at': datetime.now().isoformat(),
            'total_feeds': len(feeds),
            'videos': metadata
        }, f, indent=2)
    
    print()
    print("=" * 60)
    print("Download Summary")
    print("=" * 60)
    print(f"  Total feeds:     {len(feeds)}")
    print(f"  Downloaded:      {successful}")
    print(f"  Skipped:         {skipped}")
    print(f"  Failed:          {failed}")
    print(f"  Output folder:   {OUTPUT_DIR}")
    print(f"  Metadata file:   {metadata_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Logo Fetcher - Fetch website logos in bulk
"""

import os
import sys
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import lxml
    HTML_PARSER = 'lxml'
except ImportError:
    HTML_PARSER = 'html.parser'


class LogoFetcher:
    """Fetch logos from websites using OG image or favicon."""

    def __init__(self, output_dir='logos', img_format='png', size=None, threads=5):
        self.output_dir = output_dir
        self.img_format = img_format.lower()
        self.size = size
        self.threads = threads

    def _ensure_url(self, domain):
        """Add https:// if missing."""
        if not domain.startswith(('http://', 'https://')):
            return f'https://{domain}'
        return domain

    def _get_safe_filename(self, url):
        """Generate safe filename from domain."""
        parsed = urlparse(url)
        return parsed.netloc.replace('.', '_')

    def get_og_image(self, domain):
        """Extract Open Graph image URL from website."""
        url = self._ensure_url(domain)
        try:
            response = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'}, allow_redirects=True)
            final_url = response.url
            soup = BeautifulSoup(response.text, HTML_PARSER)
            
            og_image = soup.find('meta', property='og:image')
            if og_image and og_image.get('content'):
                return urljoin(final_url, og_image['content'])
            
            itemprop = soup.find('meta', itemprop='image')
            if itemprop and itemprop.get('content'):
                return urljoin(final_url, itemprop['content'])
        except requests.RequestException:
            pass
        return None

    def get_favicon(self, domain):
        """Extract favicon URL from website."""
        url = self._ensure_url(domain)
        try:
            response = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'}, allow_redirects=True)
            final_url = response.url
            soup = BeautifulSoup(response.text, HTML_PARSER)
            
            icon_link = soup.find('link', rel=lambda x: x and 'icon' in x)
            if icon_link and icon_link.get('href'):
                return urljoin(final_url, icon_link['href'])
            
            shortcut = soup.find('link', rel=lambda x: x and 'shortcut' in x)
            if shortcut and shortcut.get('href'):
                return urljoin(final_url, shortcut['href'])
        except requests.RequestException:
            pass
        return urljoin(response.url if 'response' in locals() else url, '/favicon.ico')

    def download_image(self, url, output_path):
        """Download and optionally resize image."""
        try:
            response = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
            if response.status_code != 200:
                return False
            img_data = response.content
            if self.size and HAS_PIL:
                img = Image.open(BytesIO(img_data))
                if img.mode == 'RGBA':
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                img = img.resize(self.size, Image.Resampling.LANCZOS)
                save_format = 'JPEG' if self.img_format.lower() in ('jpg', 'jpeg') else self.img_format.upper()
                img.save(output_path, format=save_format)
            else:
                with open(output_path, 'wb') as f:
                    f.write(img_data)
            return True
        except Exception as e:
            print(f"Download error: {e}")
            return False

    def fetch(self, domain):
        """Fetch logo for a single domain."""
        os.makedirs(self.output_dir, exist_ok=True)
        
        domain_url = self._ensure_url(domain)
        safe_name = self._get_safe_filename(domain_url)
        ext = self.img_format
        output_path = os.path.join(self.output_dir, f'{safe_name}.{ext}')

        og_url = self.get_og_image(domain)
        if og_url and self.download_image(og_url, output_path):
            return domain, output_path

        favicon_url = self.get_favicon(domain)
        if favicon_url and self.download_image(favicon_url, output_path):
            return domain, output_path

        return domain, None

    def fetch_batch(self, domains):
        """Fetch logos for multiple domains in parallel."""
        results = {'success': [], 'failed': []}
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = {executor.submit(self.fetch, domain): domain for domain in domains}
            for future in as_completed(futures):
                domain, path = future.result()
                if path:
                    print(f"[{domain}] Saved: {path}")
                    results['success'].append((domain, path))
                else:
                    print(f"[{domain}] Failed")
                    results['failed'].append(domain)
        return results


def parse_size(size_str):
    """Parse size string like '128' or '128x128'."""
    if not size_str:
        return None
    if 'x' in size_str:
        w, h = size_str.split('x')
        return (int(w), int(h))
    s = int(size_str)
    return (s, s)


def main():
    parser = argparse.ArgumentParser(
        description='Fetch logos from websites',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s google.com apple.com
  %(prog)s -f domains.txt
  %(prog)s github.com --format jpg --size 256
  %(prog)s -o my_logos -t 10 -f list.txt --format png --size 128x128
'''
    )
    parser.add_argument('domains', nargs='*', help='Domain(s) to fetch')
    parser.add_argument('-f', '--file', help='File with domains (one per line)')
    parser.add_argument('-o', '--output', default='logos', help='Output directory')
    parser.add_argument('-t', '--threads', type=int, default=5, help='Parallel threads')
    parser.add_argument('--format', choices=['png', 'jpg', 'jpeg'], default='png', help='Image format')
    parser.add_argument('--size', help='Resize (e.g., 128, 256x256)')

    args = parser.parse_args()

    size = parse_size(args.size)
    if size and not HAS_PIL:
        print("Install Pillow for resizing: pip install Pillow")
        size = None

    domains = []
    if args.file:
        if os.path.isfile(args.file):
            with open(args.file) as f:
                domains = [line.strip() for line in f if line.strip()]
        else:
            sys.exit(f"Error: File not found: {args.file}")
    elif args.domains:
        domains = args.domains
    else:
        parser.print_help()
        sys.exit(1)

    fetcher = LogoFetcher(args.output, args.format, size, args.threads)
    print(f"Fetching {len(domains)} logo(s)...")
    results = fetcher.fetch_batch(domains)
    print(f"Done! Success: {len(results['success'])}, Failed: {len(results['failed'])}")


if __name__ == '__main__':
    main()
# Logo Fetcher

Fetch website logos in bulk using Python.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Single domain
python fetch_logo.py google.com

# Multiple domains
python fetch_logo.py google.com apple.com github.com

# From file (one domain per line)
python fetch_logo.py -f domains.txt

# With output format and size
python fetch_logo.py google.com --format jpg --size 256

# Custom output directory
python fetch_logo.py -f domains.txt -o my_logos --size 128x128
```

## Options

| Flag | Description | Default |
|------|-------------|---------|
| `-f, --file` | File with domains (one per line) | - |
| `-o, --output` | Output directory | `logos` |
| `-t, --threads` | Parallel threads | 5 |
| `--format` | Image format (png, jpg, jpeg) | `png` |
| `--size` | Resize image (e.g., 128, 256x256) | - |

## Examples

```bash
# Fetch 256x256 PNG logos for all domains in file
python fetch_logo.py -f domains.txt --format png --size 256

# Fetch JPG logos with custom thread count
python fetch_logo.py google.com apple.com --format jpg -t 10

# Resize to specific dimensions
python fetch_logo.py github.com --format png --size 512x512
```

## Output

Logos saved as `{domain}.{format}` in the output directory:

```
logos/
├── google_com.png
├── apple_com.png
└── github_com.png
```
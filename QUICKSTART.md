# Quick Start Guide

Get up and running with AI Web Scraper in minutes!

## Prerequisites

1. **Python 3.8+** installed on your system
2. **Tesseract OCR** installed (for image text extraction)

### Installing Tesseract OCR

**Windows:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Run the installer and add to PATH

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install tesseract-ocr
```

## Installation

1. **Clone or download** the project
2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Quick Usage

### Scrape Atlassian Jira Documentation (Ready to Run!)

```bash
python scrape_atlassian.py
```

This will:
- Scrape the entire Atlassian Jira Service Management documentation
- Process images with OCR
- Generate a comprehensive markdown file in the `output/` folder

### Scrape Any Website

```bash
python main.py --url "https://example.com"
```

### Common Options

```bash
# Limit pages and add delay
python main.py --url "https://docs.python.org" --max-pages 100 --delay 2

# Disable OCR for faster scraping
python main.py --url "https://example.com" --no-ocr

# Custom output file
python main.py --url "https://example.com" --output "my_docs.txt"

# Verbose logging
python main.py --url "https://example.com" --verbose
```

## What You Get

The scraper generates:

1. **Main Documentation File** (`output/domain_timestamp.txt`)
   - Complete markdown documentation
   - All page content
   - Text extracted from images (OCR)
   - Structured navigation

2. **Summary File** (`output/domain_summary_timestamp.txt`)
   - Scraping statistics
   - List of processed pages
   - Error reports

3. **Log Files** (`logs/scraper_timestamp.log`)
   - Detailed scraping logs
   - Debug information

## Example Output Structure

```markdown
# Website Documentation: support.atlassian.com

**Source:** https://support.atlassian.com/jira-service-management-cloud
**Generated:** 2024-01-15 14:30:22
**Pages Scraped:** 156
**Total Words:** 45,234

## Table of Contents

1. [Getting Started](#page-1-getting-started)
2. [Configuration](#page-2-configuration)
...

## 1. Getting Started {#page-1-getting-started}

**URL:** https://support.atlassian.com/jira-service-management-cloud/getting-started

### Content

Welcome to Jira Service Management...

### Text Extracted from Images

#### Image 1
```
Configuration Screenshot:
Settings > General > Enable notifications
```

---
```

## Configuration

Edit `config/config.yaml` to customize:

```yaml
crawling:
  max_pages: 1000
  max_depth: 10
  delay_between_requests: 1.0

ocr:
  enabled: true
  language: 'eng'
```

## Troubleshooting

**"Tesseract not found"**
- Make sure Tesseract OCR is installed and in your PATH
- On Windows, the scraper will try common installation paths automatically

**"Too many requests" errors**
- Increase the delay: `--delay 3`
- Reduce max pages: `--max-pages 50`

**Empty or incomplete results**
- Some sites require JavaScript - try the selenium option in config
- Check the logs for specific error messages

## Next Steps

1. **Review the output** - Check the generated markdown file
2. **Customize config** - Edit `config/config.yaml` for your needs
3. **Use for training** - The markdown file is perfect for GPT knowledge bases!

## Need Help?

Check the main README.md for detailed documentation and advanced usage examples.

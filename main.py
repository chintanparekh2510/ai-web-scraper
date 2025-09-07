#!/usr/bin/env python3
"""
AI Web Scraper - Main Entry Point

A comprehensive web scraper that crawls entire websites, processes images with OCR,
and generates structured markdown documentation.
"""

import argparse
import os
import sys
import logging
from datetime import datetime
from urllib.parse import urlparse

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.scraper import WebScraper


def setup_logging(verbose: bool = False) -> None:
    """Set up logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(f'logs/scraper_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )


def validate_url(url: str) -> str:
    """Validate and normalize the input URL."""
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")
    
    return url


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='AI Web Scraper - Crawl websites and generate markdown documentation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --url "https://support.atlassian.com/jira-service-management-cloud"
  %(prog)s --url "example.com" --output "example_docs.txt" --max-pages 100
  %(prog)s --url "docs.python.org" --config "custom_config.yaml" --verbose
        """
    )
    
    # Required arguments
    parser.add_argument(
        '--url', '-u',
        required=True,
        help='Root URL to start crawling from'
    )
    
    # Optional arguments
    parser.add_argument(
        '--output', '-o',
        help='Output file path (default: auto-generated based on domain and timestamp)'
    )
    
    parser.add_argument(
        '--config', '-c',
        default='config/config.yaml',
        help='Configuration file path (default: config/config.yaml)'
    )
    
    parser.add_argument(
        '--max-pages',
        type=int,
        help='Maximum number of pages to crawl (overrides config)'
    )
    
    parser.add_argument(
        '--max-depth',
        type=int,
        help='Maximum crawl depth (overrides config)'
    )
    
    parser.add_argument(
        '--no-ocr',
        action='store_true',
        help='Disable OCR processing of images'
    )
    
    parser.add_argument(
        '--delay',
        type=float,
        help='Delay between requests in seconds (overrides config)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be crawled without actually crawling'
    )
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        # Validate URL
        url = validate_url(args.url)
        logger.info(f"Starting scrape of: {url}")
        
        # Create output directory
        os.makedirs('output', exist_ok=True)
        
        # Initialize scraper
        scraper = WebScraper(args.config)
        
        # Apply command line overrides to config
        if args.max_pages:
            scraper.config['crawling']['max_pages'] = args.max_pages
        
        if args.max_depth:
            scraper.config['crawling']['max_depth'] = args.max_depth
        
        if args.no_ocr:
            scraper.config['ocr']['enabled'] = False
        
        if args.delay:
            scraper.config['crawling']['delay_between_requests'] = args.delay
        
        # Log configuration
        logger.info(f"Configuration:")
        logger.info(f"  Max pages: {scraper.config['crawling']['max_pages']}")
        logger.info(f"  Max depth: {scraper.config['crawling']['max_depth']}")
        logger.info(f"  OCR enabled: {scraper.config['ocr']['enabled']}")
        logger.info(f"  Delay: {scraper.config['crawling']['delay_between_requests']}s")
        
        if args.dry_run:
            logger.info("DRY RUN MODE - discovering URLs only")
            urls = scraper.crawler.discover_urls(url)
            logger.info(f"Would crawl {len(urls)} URLs:")
            for i, discovered_url in enumerate(urls[:20], 1):  # Show first 20
                logger.info(f"  {i}. {discovered_url}")
            if len(urls) > 20:
                logger.info(f"  ... and {len(urls) - 20} more URLs")
            return
        
        # Start crawling
        start_time = datetime.now()
        output_file = scraper.crawl(url, args.output)
        end_time = datetime.now()
        
        # Show results
        duration = end_time - start_time
        stats = scraper.get_stats()
        
        logger.info("=" * 50)
        logger.info("SCRAPING COMPLETED SUCCESSFULLY")
        logger.info("=" * 50)
        logger.info(f"Duration: {duration}")
        logger.info(f"Pages crawled: {stats['pages_crawled']}")
        logger.info(f"Images processed: {stats['images_processed']}")
        logger.info(f"Errors: {stats['errors']}")
        logger.info(f"Output file: {output_file}")
        logger.info(f"File size: {os.path.getsize(output_file):,} bytes")
        
        # Generate summary file
        try:
            domain = urlparse(url).netloc.replace('.', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            summary_file = f"output/{domain}_summary_{timestamp}.txt"
            
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(f"AI Web Scraper Summary\n")
                f.write(f"=====================\n\n")
                f.write(f"URL: {url}\n")
                f.write(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Completed: {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Duration: {duration}\n")
                f.write(f"Pages crawled: {stats['pages_crawled']}\n")
                f.write(f"Images processed: {stats['images_processed']}\n")
                f.write(f"Errors: {stats['errors']}\n")
                f.write(f"Output file: {output_file}\n")
                f.write(f"File size: {os.path.getsize(output_file):,} bytes\n")
            
            logger.info(f"Summary saved to: {summary_file}")
            
        except Exception as e:
            logger.warning(f"Could not create summary file: {e}")
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        sys.exit(1)
    
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        if args.verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()

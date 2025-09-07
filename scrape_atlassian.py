#!/usr/bin/env python3
"""
Quick script to scrape Atlassian Jira Service Management documentation.
This is a specialized script for the specific use case mentioned by the user.
"""

import os
import sys
import logging
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.scraper import WebScraper


def main():
    """Scrape Atlassian Jira Service Management documentation."""
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    # Target URL
    url = "https://support.atlassian.com/jira-service-management-cloud"
    
    # Create output directory
    os.makedirs('output', exist_ok=True)
    
    # Generate output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"output/atlassian_jira_docs_{timestamp}.txt"
    
    logger.info("=" * 60)
    logger.info("AI Web Scraper - Atlassian Jira Service Management Docs")
    logger.info("=" * 60)
    logger.info(f"Target URL: {url}")
    logger.info(f"Output file: {output_file}")
    logger.info("")
    
    try:
        # Initialize scraper with default config
        scraper = WebScraper()
        
        # Customize config for Atlassian documentation
        scraper.config['crawling']['max_pages'] = 500  # Reasonable limit
        scraper.config['crawling']['max_depth'] = 8    # Deep enough for docs
        scraper.config['crawling']['delay_between_requests'] = 2.0  # Be respectful
        
        # Enable OCR for screenshots and diagrams
        scraper.config['ocr']['enabled'] = True
        
        # Configure content extraction for documentation
        scraper.config['content']['min_text_length'] = 30
        
        logger.info("Configuration:")
        logger.info(f"  Max pages: {scraper.config['crawling']['max_pages']}")
        logger.info(f"  Max depth: {scraper.config['crawling']['max_depth']}")
        logger.info(f"  OCR enabled: {scraper.config['ocr']['enabled']}")
        logger.info(f"  Request delay: {scraper.config['crawling']['delay_between_requests']}s")
        logger.info("")
        
        # Start scraping
        start_time = datetime.now()
        logger.info("Starting crawl...")
        
        result_file = scraper.crawl(url, output_file)
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        # Get statistics
        stats = scraper.get_stats()
        
        # Show results
        logger.info("")
        logger.info("=" * 50)
        logger.info("SCRAPING COMPLETED SUCCESSFULLY!")
        logger.info("=" * 50)
        logger.info(f"Duration: {duration}")
        logger.info(f"Pages crawled: {stats['pages_crawled']}")
        logger.info(f"Images processed: {stats['images_processed']}")
        logger.info(f"Errors encountered: {stats['errors']}")
        logger.info(f"Output file: {result_file}")
        
        # Check file size
        if os.path.exists(result_file):
            file_size = os.path.getsize(result_file)
            logger.info(f"File size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")
        
        logger.info("")
        logger.info("The documentation has been saved as a single markdown file.")
        logger.info("You can now use this file as a knowledge base for GPT training!")
        logger.info("")
        logger.info("Next steps:")
        logger.info("1. Review the generated file for quality")
        logger.info("2. Edit or clean up content if needed")
        logger.info("3. Use the file for GPT training or as reference documentation")
        
    except KeyboardInterrupt:
        logger.info("\nScraping interrupted by user")
        sys.exit(1)
    
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()

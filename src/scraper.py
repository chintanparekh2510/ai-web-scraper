"""
Main Web Scraper class that orchestrates the crawling process.
"""

import os
import yaml
import logging
from urllib.parse import urljoin, urlparse
from typing import Set, List, Dict, Optional
from datetime import datetime

from .crawler import WebCrawler
from .content_extractor import ContentExtractor
from .ocr_processor import OCRProcessor
from .markdown_generator import MarkdownGenerator


class WebScraper:
    """Main web scraper class that coordinates all scraping activities."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the web scraper with configuration."""
        self.config = self._load_config(config_path)
        self.crawler = WebCrawler(self.config)
        self.content_extractor = ContentExtractor(self.config)
        self.ocr_processor = OCRProcessor(self.config) if self.config['ocr']['enabled'] else None
        self.markdown_generator = MarkdownGenerator(self.config)
        
        # Set up logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """Get default configuration if config file is not found."""
        return {
            'crawling': {
                'max_pages': 1000,
                'max_depth': 10,
                'delay_between_requests': 1.0,
                'timeout': 30,
                'respect_robots_txt': True
            },
            'content': {
                'extract_main_content': True,
                'remove_navigation': True,
                'remove_ads': True,
                'remove_comments': True,
                'min_text_length': 50
            },
            'ocr': {
                'enabled': True,
                'language': 'eng',
                'config': '--psm 6',
                'min_image_size': 100,
                'max_image_size': 2000,
                'supported_formats': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']
            },
            'output': {
                'format': 'markdown',
                'single_file': True,
                'include_metadata': True,
                'include_urls': True,
                'include_timestamps': True
            },
            'filters': {
                'exclude_extensions': ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip', '.rar'],
                'exclude_patterns': ['/admin/', '/login/', '/logout/', '/search?', '#'],
                'include_patterns': []
            }
        }
    
    def crawl(self, root_url: str, output_file: str = None) -> str:
        """
        Crawl a website starting from the root URL.
        
        Args:
            root_url: The starting URL to crawl from
            output_file: Optional output file path
            
        Returns:
            Path to the generated output file
        """
        self.logger.info(f"Starting crawl of {root_url}")
        
        # Generate output filename if not provided
        if not output_file:
            domain = urlparse(root_url).netloc.replace('.', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"output/{domain}_{timestamp}.txt"
        
        # Create output directory if it doesn't exist
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        try:
            # Step 1: Discover all URLs to crawl
            self.logger.info("Discovering URLs...")
            urls_to_crawl = self.crawler.discover_urls(root_url)
            self.logger.info(f"Found {len(urls_to_crawl)} URLs to crawl")
            
            # Step 2: Crawl each URL and extract content
            self.logger.info("Extracting content from pages...")
            pages_data = []
            
            for i, url in enumerate(urls_to_crawl, 1):
                self.logger.info(f"Processing page {i}/{len(urls_to_crawl)}: {url}")
                
                try:
                    # Get page content
                    html_content = self.crawler.fetch_page(url)
                    if not html_content:
                        continue
                    
                    # Extract text content
                    page_data = self.content_extractor.extract_content(html_content, url)
                    
                    # Process images with OCR if enabled
                    if self.ocr_processor and page_data.get('images'):
                        self.logger.info(f"Processing {len(page_data['images'])} images with OCR")
                        ocr_results = []
                        for img_url in page_data['images']:
                            ocr_text = self.ocr_processor.process_image(img_url)
                            if ocr_text:
                                ocr_results.append({
                                    'url': img_url,
                                    'text': ocr_text
                                })
                        page_data['ocr_results'] = ocr_results
                    
                    pages_data.append(page_data)
                    
                except Exception as e:
                    self.logger.error(f"Error processing {url}: {str(e)}")
                    continue
            
            # Step 3: Generate markdown output
            self.logger.info("Generating markdown output...")
            self.markdown_generator.generate_markdown(pages_data, output_file, root_url)
            
            self.logger.info(f"Crawling completed. Output saved to: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Crawling failed: {str(e)}")
            raise
    
    def get_stats(self) -> Dict:
        """Get crawling statistics."""
        return {
            'pages_crawled': len(self.crawler.visited_urls),
            'images_processed': self.ocr_processor.images_processed if self.ocr_processor else 0,
            'errors': len(self.crawler.errors)
        }

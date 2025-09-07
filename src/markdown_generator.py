"""
Markdown generator module for creating structured output files.
"""

import os
from datetime import datetime
from typing import List, Dict
import logging


class MarkdownGenerator:
    """Generates markdown documentation from scraped content."""
    
    def __init__(self, config: Dict):
        """Initialize markdown generator with configuration."""
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def generate_markdown(self, pages_data: List[Dict], output_file: str, root_url: str) -> None:
        """
        Generate markdown file from scraped pages data.
        
        Args:
            pages_data: List of page data dictionaries
            output_file: Path to output file
            root_url: Root URL that was scraped
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                # Write header
                self._write_header(f, root_url, pages_data)
                
                # Write table of contents if multiple pages
                if len(pages_data) > 1:
                    self._write_table_of_contents(f, pages_data)
                
                # Write content for each page
                for i, page_data in enumerate(pages_data, 1):
                    self._write_page_content(f, page_data, i)
                
                # Write footer with statistics
                self._write_footer(f, pages_data, root_url)
            
            self.logger.info(f"Markdown file generated: {output_file}")
            
        except Exception as e:
            self.logger.error(f"Error generating markdown file: {e}")
            raise
    
    def _write_header(self, f, root_url: str, pages_data: List[Dict]) -> None:
        """Write the header section of the markdown file."""
        from urllib.parse import urlparse
        
        domain = urlparse(root_url).netloc
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        f.write(f"# Website Documentation: {domain}\n\n")
        f.write(f"**Source:** {root_url}\n")
        f.write(f"**Generated:** {timestamp}\n")
        f.write(f"**Pages Scraped:** {len(pages_data)}\n")
        f.write(f"**Total Words:** {sum(page.get('word_count', 0) for page in pages_data):,}\n\n")
        f.write("---\n\n")
    
    def _write_table_of_contents(self, f, pages_data: List[Dict]) -> None:
        """Write table of contents."""
        f.write("## Table of Contents\n\n")
        
        for i, page_data in enumerate(pages_data, 1):
            title = page_data.get('title', 'Untitled Page')
            # Create anchor link from title
            anchor = self._create_anchor(title, i)
            f.write(f"{i}. [{title}](#{anchor})\n")
        
        f.write("\n---\n\n")
    
    def _write_page_content(self, f, page_data: Dict, page_number: int) -> None:
        """Write content for a single page."""
        title = page_data.get('title', 'Untitled Page')
        url = page_data.get('url', '')
        content = page_data.get('content', '')
        description = page_data.get('description', '')
        images = page_data.get('images', [])
        ocr_results = page_data.get('ocr_results', [])
        word_count = page_data.get('word_count', 0)
        
        # Page header
        anchor = self._create_anchor(title, page_number)
        f.write(f"## {page_number}. {title} {{#{anchor}}}\n\n")
        
        if self.config['output']['include_urls']:
            f.write(f"**URL:** {url}\n")
        
        if self.config['output']['include_metadata']:
            f.write(f"**Word Count:** {word_count:,}\n")
            if images:
                f.write(f"**Images Found:** {len(images)}\n")
        
        f.write("\n")
        
        # Description
        if description:
            f.write(f"**Description:** {description}\n\n")
        
        # Main content
        if content:
            f.write("### Content\n\n")
            f.write(f"{content}\n\n")
        
        # OCR results from images
        if ocr_results:
            f.write("### Text Extracted from Images\n\n")
            for i, ocr_result in enumerate(ocr_results, 1):
                img_url = ocr_result.get('url', '')
                ocr_text = ocr_result.get('text', '')
                
                if ocr_text:
                    f.write(f"#### Image {i}\n")
                    if self.config['output']['include_urls']:
                        f.write(f"**Source:** {img_url}\n\n")
                    f.write(f"```\n{ocr_text}\n```\n\n")
        
        # Links found on page (optional, only if not too many)
        links = page_data.get('links', [])
        if links and len(links) <= 20:  # Only show if not too many
            f.write("### Links Found on This Page\n\n")
            for link in links[:10]:  # Limit to first 10
                link_text = link.get('text', 'Link')
                link_url = link.get('url', '')
                f.write(f"- [{link_text}]({link_url})\n")
            
            if len(links) > 10:
                f.write(f"- ... and {len(links) - 10} more links\n")
            f.write("\n")
        
        # Error information if any
        if 'error' in page_data:
            f.write(f"**Note:** Error occurred while processing this page: {page_data['error']}\n\n")
        
        f.write("---\n\n")
    
    def _write_footer(self, f, pages_data: List[Dict], root_url: str) -> None:
        """Write footer with statistics and metadata."""
        f.write("## Scraping Summary\n\n")
        
        # Calculate statistics
        total_pages = len(pages_data)
        total_words = sum(page.get('word_count', 0) for page in pages_data)
        total_images = sum(len(page.get('images', [])) for page in pages_data)
        total_ocr_results = sum(len(page.get('ocr_results', [])) for page in pages_data)
        pages_with_errors = len([page for page in pages_data if 'error' in page])
        
        f.write(f"- **Total Pages Processed:** {total_pages}\n")
        f.write(f"- **Total Words Extracted:** {total_words:,}\n")
        f.write(f"- **Total Images Found:** {total_images}\n")
        f.write(f"- **Images Processed with OCR:** {total_ocr_results}\n")
        f.write(f"- **Pages with Errors:** {pages_with_errors}\n")
        
        if self.config['output']['include_timestamps']:
            f.write(f"- **Generation Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        f.write(f"\n**Original Source:** {root_url}\n\n")
        
        # Add configuration info
        f.write("### Scraping Configuration\n\n")
        f.write(f"- **Max Pages:** {self.config['crawling']['max_pages']}\n")
        f.write(f"- **Max Depth:** {self.config['crawling']['max_depth']}\n")
        f.write(f"- **OCR Enabled:** {self.config['ocr']['enabled']}\n")
        f.write(f"- **Delay Between Requests:** {self.config['crawling']['delay_between_requests']}s\n")
        
        f.write("\n---\n\n")
        f.write("*Generated by AI Web Scraper*\n")
    
    def _create_anchor(self, title: str, page_number: int) -> str:
        """Create URL anchor from title."""
        import re
        
        # Create anchor from title
        anchor = re.sub(r'[^\w\s-]', '', title.lower())
        anchor = re.sub(r'[-\s]+', '-', anchor)
        anchor = f"page-{page_number}-{anchor}"
        
        return anchor.strip('-')
    
    def generate_summary_file(self, pages_data: List[Dict], output_dir: str, root_url: str) -> str:
        """
        Generate a summary file with key statistics.
        
        Args:
            pages_data: List of page data dictionaries
            output_dir: Output directory
            root_url: Root URL that was scraped
            
        Returns:
            Path to summary file
        """
        from urllib.parse import urlparse
        
        domain = urlparse(root_url).netloc.replace('.', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        summary_file = os.path.join(output_dir, f"{domain}_summary_{timestamp}.txt")
        
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(f"SCRAPING SUMMARY FOR: {root_url}\n")
                f.write("=" * 50 + "\n\n")
                
                # Basic stats
                f.write(f"Pages scraped: {len(pages_data)}\n")
                f.write(f"Total words: {sum(page.get('word_count', 0) for page in pages_data):,}\n")
                f.write(f"Total images: {sum(len(page.get('images', [])) for page in pages_data)}\n")
                f.write(f"OCR processed: {sum(len(page.get('ocr_results', [])) for page in pages_data)}\n")
                
                # Page list
                f.write("\nPAGES PROCESSED:\n")
                f.write("-" * 30 + "\n")
                for i, page in enumerate(pages_data, 1):
                    f.write(f"{i}. {page.get('title', 'Untitled')} ({page.get('word_count', 0)} words)\n")
                    f.write(f"   {page.get('url', '')}\n")
                
                # Errors
                errors = [page for page in pages_data if 'error' in page]
                if errors:
                    f.write(f"\nERRORS ({len(errors)}):\n")
                    f.write("-" * 20 + "\n")
                    for page in errors:
                        f.write(f"- {page.get('url', 'Unknown URL')}: {page.get('error', 'Unknown error')}\n")
            
            return summary_file
            
        except Exception as e:
            self.logger.error(f"Error generating summary file: {e}")
            raise

"""
Content extraction module for parsing HTML and extracting meaningful content.
"""

import re
from typing import Dict, List, Optional
from bs4 import BeautifulSoup, Comment
from urllib.parse import urljoin, urlparse
import logging


class ContentExtractor:
    """Extracts meaningful content from HTML pages."""
    
    def __init__(self, config: Dict):
        """Initialize content extractor with configuration."""
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def extract_content(self, html: str, url: str) -> Dict:
        """
        Extract content from HTML.
        
        Args:
            html: Raw HTML content
            url: URL of the page
            
        Returns:
            Dictionary containing extracted content
        """
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Remove unwanted elements
            self._clean_soup(soup)
            
            # Extract basic metadata
            title = self._extract_title(soup)
            description = self._extract_description(soup)
            
            # Extract main content
            main_content = self._extract_main_content(soup)
            
            # Extract images
            images = self._extract_images(soup, url)
            
            # Extract links
            links = self._extract_links(soup, url)
            
            return {
                'url': url,
                'title': title,
                'description': description,
                'content': main_content,
                'images': images,
                'links': links,
                'word_count': len(main_content.split()) if main_content else 0
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting content from {url}: {e}")
            return {
                'url': url,
                'title': '',
                'description': '',
                'content': '',
                'images': [],
                'links': [],
                'word_count': 0,
                'error': str(e)
            }
    
    def _clean_soup(self, soup: BeautifulSoup) -> None:
        """Remove unwanted elements from the soup."""
        # Remove comments
        if self.config['content']['remove_comments']:
            comments = soup.find_all(string=lambda text: isinstance(text, Comment))
            for comment in comments:
                comment.extract()
        
        # Remove navigation elements
        if self.config['content']['remove_navigation']:
            nav_selectors = [
                'nav', '.nav', '.navigation', '.navbar',
                '.menu', '.breadcrumb', '.sidebar',
                'header', 'footer', '.header', '.footer'
            ]
            for selector in nav_selectors:
                for element in soup.select(selector):
                    element.decompose()
        
        # Remove ads and promotional content
        if self.config['content']['remove_ads']:
            ad_selectors = [
                '.ad', '.ads', '.advertisement', '.promo',
                '.banner', '.sponsor', '.popup', '.modal',
                '[id*="ad"]', '[class*="ad"]'
            ]
            for selector in ad_selectors:
                for element in soup.select(selector):
                    element.decompose()
        
        # Remove script and style tags
        for tag in soup(['script', 'style', 'noscript']):
            tag.decompose()
        
        # Remove elements with common non-content classes
        non_content_classes = [
            'social', 'share', 'related', 'recommended',
            'comments', 'comment-form', 'newsletter',
            'search-form', 'login-form'
        ]
        
        for class_name in non_content_classes:
            for element in soup.find_all(attrs={'class': re.compile(class_name, re.I)}):
                element.decompose()
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        # Try different title sources in order of preference
        title_sources = [
            soup.find('h1'),
            soup.find('title'),
            soup.find('meta', attrs={'property': 'og:title'}),
            soup.find('meta', attrs={'name': 'twitter:title'})
        ]
        
        for source in title_sources:
            if source:
                if source.name == 'meta':
                    title = source.get('content', '').strip()
                else:
                    title = source.get_text().strip()
                
                if title:
                    return self._clean_text(title)
        
        return "Untitled Page"
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract page description."""
        # Try meta description first
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            desc = meta_desc.get('content', '').strip()
            if desc:
                return self._clean_text(desc)
        
        # Try Open Graph description
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc:
            desc = og_desc.get('content', '').strip()
            if desc:
                return self._clean_text(desc)
        
        # Try first paragraph
        first_p = soup.find('p')
        if first_p:
            desc = first_p.get_text().strip()
            if len(desc) > 50:
                return self._clean_text(desc[:200] + '...' if len(desc) > 200 else desc)
        
        return ""
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from the page."""
        # Try to find main content area
        main_selectors = [
            'main', '[role="main"]', '.main-content',
            '.content', '.post-content', '.article-content',
            '.entry-content', 'article', '.article'
        ]
        
        main_content = None
        for selector in main_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        # If no main content area found, use body
        if not main_content:
            main_content = soup.find('body')
        
        if not main_content:
            return ""
        
        # Extract text from the main content
        text_content = []
        
        # Process different elements
        for element in main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'div']):
            text = element.get_text().strip()
            
            # Skip if text is too short
            if len(text) < self.config['content']['min_text_length']:
                continue
            
            # Clean and add text
            clean_text = self._clean_text(text)
            if clean_text and clean_text not in text_content:
                text_content.append(clean_text)
        
        return '\n\n'.join(text_content)
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract image URLs from the page."""
        images = []
        
        for img in soup.find_all('img'):
            src = img.get('src') or img.get('data-src')
            if not src:
                continue
            
            # Convert relative URLs to absolute
            img_url = urljoin(base_url, src)
            
            # Check if image format is supported
            supported_formats = self.config['ocr']['supported_formats']
            if any(img_url.lower().endswith(f'.{fmt}') for fmt in supported_formats):
                images.append(img_url)
        
        return images
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Extract internal links from the page."""
        links = []
        base_domain = urlparse(base_url).netloc
        
        for link in soup.find_all('a', attrs={'href': True}):
            href = link['href'].strip()
            if not href or href.startswith('#'):
                continue
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)
            
            # Only include internal links
            if urlparse(absolute_url).netloc == base_domain:
                link_text = link.get_text().strip()
                if link_text:
                    links.append({
                        'url': absolute_url,
                        'text': self._clean_text(link_text)
                    })
        
        return links
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might cause issues
        text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', text)
        
        # Remove multiple consecutive punctuation
        text = re.sub(r'[.]{3,}', '...', text)
        text = re.sub(r'[-]{3,}', '---', text)
        
        return text.strip()

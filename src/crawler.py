"""
Web crawler module for discovering and fetching URLs.
"""

import time
import requests
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser
from typing import Set, List, Dict, Optional
from bs4 import BeautifulSoup
import logging
from fake_useragent import UserAgent
from tqdm import tqdm


class WebCrawler:
    """Web crawler that discovers and fetches URLs from websites."""
    
    def __init__(self, config: Dict):
        """Initialize the web crawler with configuration."""
        self.config = config
        self.visited_urls: Set[str] = set()
        self.pending_urls: Set[str] = set()
        self.errors: List[Dict] = []
        self.session = requests.Session()
        self.logger = logging.getLogger(__name__)
        
        # Set up user agent
        try:
            ua = UserAgent()
            self.session.headers.update({'User-Agent': ua.random})
        except Exception:
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
        
        # Set up session with retry strategy
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def _can_fetch(self, url: str, base_domain: str) -> bool:
        """Check if we can fetch the URL based on robots.txt and filters."""
        parsed_url = urlparse(url)
        
        # Check if URL is from the same domain
        if parsed_url.netloc != base_domain:
            return False
        
        # Check robots.txt if enabled
        if self.config['crawling']['respect_robots_txt']:
            try:
                robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
                rp = RobotFileParser()
                rp.set_url(robots_url)
                rp.read()
                if not rp.can_fetch(self.session.headers.get('User-Agent', '*'), url):
                    return False
            except Exception as e:
                self.logger.warning(f"Could not check robots.txt: {e}")
        
        # Check exclude patterns
        for pattern in self.config['filters']['exclude_patterns']:
            if pattern in url:
                return False
        
        # Check exclude extensions
        for ext in self.config['filters']['exclude_extensions']:
            if url.lower().endswith(ext.lower()):
                return False
        
        # Check include patterns (if specified)
        include_patterns = self.config['filters']['include_patterns']
        if include_patterns:
            if not any(pattern in url for pattern in include_patterns):
                return False
        
        return True
    
    def _normalize_url(self, url: str) -> str:
        """Normalize URL by removing fragments and query parameters."""
        parsed = urlparse(url)
        # Remove fragment and some query parameters
        normalized = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            '',  # Remove query for now - can be customized
            ''   # Remove fragment
        ))
        return normalized.rstrip('/')
    
    def _extract_links(self, html: str, base_url: str) -> Set[str]:
        """Extract all links from HTML content."""
        links = set()
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Find all anchor tags with href
            for link in soup.find_all('a', href=True):
                href = link['href'].strip()
                if not href or href.startswith('#'):
                    continue
                
                # Convert relative URLs to absolute
                absolute_url = urljoin(base_url, href)
                normalized_url = self._normalize_url(absolute_url)
                
                if normalized_url:
                    links.add(normalized_url)
                    
        except Exception as e:
            self.logger.error(f"Error extracting links from {base_url}: {e}")
        
        return links
    
    def discover_urls(self, root_url: str) -> List[str]:
        """
        Discover all URLs to crawl starting from root URL.
        
        Args:
            root_url: The starting URL
            
        Returns:
            List of URLs to crawl
        """
        root_url = self._normalize_url(root_url)
        base_domain = urlparse(root_url).netloc
        
        self.pending_urls.add(root_url)
        discovered_urls = []
        
        max_pages = self.config['crawling']['max_pages']
        max_depth = self.config['crawling']['max_depth']
        
        with tqdm(desc="Discovering URLs", unit="pages") as pbar:
            current_depth = 0
            
            while self.pending_urls and current_depth < max_depth:
                if max_pages > 0 and len(discovered_urls) >= max_pages:
                    break
                
                # Process current level
                current_level_urls = list(self.pending_urls)
                self.pending_urls.clear()
                
                for url in current_level_urls:
                    if url in self.visited_urls:
                        continue
                    
                    if max_pages > 0 and len(discovered_urls) >= max_pages:
                        break
                    
                    if not self._can_fetch(url, base_domain):
                        continue
                    
                    try:
                        # Fetch the page
                        html = self.fetch_page(url)
                        if html:
                            discovered_urls.append(url)
                            self.visited_urls.add(url)
                            
                            # Extract links for next level
                            new_links = self._extract_links(html, url)
                            for link in new_links:
                                if (link not in self.visited_urls and 
                                    link not in self.pending_urls and
                                    self._can_fetch(link, base_domain)):
                                    self.pending_urls.add(link)
                            
                            pbar.update(1)
                            pbar.set_postfix({
                                'found': len(discovered_urls),
                                'pending': len(self.pending_urls),
                                'depth': current_depth
                            })
                        
                    except Exception as e:
                        self.logger.error(f"Error processing {url}: {e}")
                        self.errors.append({
                            'url': url,
                            'error': str(e),
                            'depth': current_depth
                        })
                
                current_depth += 1
        
        self.logger.info(f"Discovered {len(discovered_urls)} URLs at depth {current_depth}")
        return discovered_urls
    
    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch a single page and return its HTML content.
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content or None if failed
        """
        try:
            # Rate limiting
            time.sleep(self.config['crawling']['delay_between_requests'])
            
            response = self.session.get(
                url,
                timeout=self.config['crawling']['timeout'],
                allow_redirects=True
            )
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                self.logger.warning(f"Skipping non-HTML content: {url}")
                return None
            
            return response.text
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to fetch {url}: {e}")
            self.errors.append({
                'url': url,
                'error': str(e),
                'type': 'fetch_error'
            })
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error fetching {url}: {e}")
            return None

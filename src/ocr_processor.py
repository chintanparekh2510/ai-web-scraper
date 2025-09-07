"""
OCR processing module using Tesseract OCR to extract text from images.
"""

import io
import requests
from PIL import Image
import pytesseract
from typing import Optional, Dict
import logging
import tempfile
import os


class OCRProcessor:
    """Processes images using Tesseract OCR to extract text."""
    
    def __init__(self, config: Dict):
        """Initialize OCR processor with configuration."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.images_processed = 0
        
        # Configure tesseract path if needed (Windows)
        if os.name == 'nt':  # Windows
            # Try common installation paths
            possible_paths = [
                r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                r'C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'.format(os.getenv('USERNAME', ''))
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    break
        
        # Test if tesseract is available
        try:
            pytesseract.get_tesseract_version()
            self.logger.info("Tesseract OCR is available")
        except Exception as e:
            self.logger.warning(f"Tesseract OCR not available: {e}")
            self.logger.warning("OCR functionality will be disabled")
    
    def process_image(self, image_url: str) -> Optional[str]:
        """
        Process a single image and extract text using OCR.
        
        Args:
            image_url: URL of the image to process
            
        Returns:
            Extracted text or None if processing failed
        """
        try:
            self.logger.debug(f"Processing image: {image_url}")
            
            # Download the image
            image = self._download_image(image_url)
            if not image:
                return None
            
            # Check image size constraints
            if not self._validate_image_size(image):
                self.logger.debug(f"Image size validation failed for {image_url}")
                return None
            
            # Preprocess image for better OCR results
            processed_image = self._preprocess_image(image)
            
            # Perform OCR
            ocr_config = self.config['ocr']['config']
            language = self.config['ocr']['language']
            
            text = pytesseract.image_to_string(
                processed_image,
                lang=language,
                config=ocr_config
            ).strip()
            
            self.images_processed += 1
            
            if text:
                self.logger.debug(f"Extracted {len(text)} characters from {image_url}")
                return self._clean_ocr_text(text)
            else:
                self.logger.debug(f"No text found in {image_url}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error processing image {image_url}: {e}")
            return None
    
    def _download_image(self, image_url: str) -> Optional[Image.Image]:
        """Download and open an image from URL."""
        try:
            # Set up headers to avoid being blocked
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(image_url, headers=headers, timeout=30, stream=True)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if not content_type.startswith('image/'):
                self.logger.warning(f"Invalid content type for {image_url}: {content_type}")
                return None
            
            # Open image
            image = Image.open(io.BytesIO(response.content))
            return image
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to download image {image_url}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to open image {image_url}: {e}")
            return None
    
    def _validate_image_size(self, image: Image.Image) -> bool:
        """Validate image size constraints."""
        width, height = image.size
        min_size = self.config['ocr']['min_image_size']
        max_size = self.config['ocr']['max_image_size']
        
        # Check minimum size
        if width < min_size or height < min_size:
            return False
        
        # Check maximum size
        if width > max_size or height > max_size:
            return False
        
        return True
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image to improve OCR accuracy."""
        try:
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Convert to grayscale for better OCR
            image = image.convert('L')
            
            # Resize if too large (while maintaining aspect ratio)
            max_size = self.config['ocr']['max_image_size']
            width, height = image.size
            
            if width > max_size or height > max_size:
                ratio = min(max_size / width, max_size / height)
                new_width = int(width * ratio)
                new_height = int(height * ratio)
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Apply some basic image enhancement
            from PIL import ImageEnhance
            
            # Increase contrast slightly
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.2)
            
            # Increase sharpness slightly
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.1)
            
            return image
            
        except Exception as e:
            self.logger.warning(f"Error preprocessing image: {e}")
            return image  # Return original if preprocessing fails
    
    def _clean_ocr_text(self, text: str) -> str:
        """Clean and normalize OCR extracted text."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        import re
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common OCR artifacts
        text = re.sub(r'[|\\]+', '', text)  # Remove common line artifacts
        text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', text)  # Remove control chars
        
        # Fix common OCR mistakes
        ocr_fixes = {
            'rn': 'm',  # Common OCR mistake
            '0': 'O',   # In words, 0 is often O
            '1': 'l',   # In words, 1 is often l
            '5': 'S',   # In words, 5 is often S
        }
        
        # Apply fixes only if the text looks like it contains words
        if any(c.isalpha() for c in text):
            for mistake, fix in ocr_fixes.items():
                # Only fix if surrounded by letters
                text = re.sub(f'(?<=[a-zA-Z]){mistake}(?=[a-zA-Z])', fix, text)
        
        # Remove lines that are too short (likely artifacts)
        lines = text.split('\n')
        cleaned_lines = [line.strip() for line in lines if len(line.strip()) > 2]
        
        return '\n'.join(cleaned_lines).strip()
    
    def process_images_batch(self, image_urls: list) -> Dict[str, str]:
        """
        Process multiple images in batch.
        
        Args:
            image_urls: List of image URLs to process
            
        Returns:
            Dictionary mapping image URLs to extracted text
        """
        results = {}
        
        for i, image_url in enumerate(image_urls, 1):
            self.logger.info(f"Processing image {i}/{len(image_urls)}: {image_url}")
            text = self.process_image(image_url)
            if text:
                results[image_url] = text
        
        return results
    
    def get_stats(self) -> Dict:
        """Get OCR processing statistics."""
        return {
            'images_processed': self.images_processed,
            'tesseract_available': self._is_tesseract_available()
        }
    
    def _is_tesseract_available(self) -> bool:
        """Check if Tesseract is available."""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

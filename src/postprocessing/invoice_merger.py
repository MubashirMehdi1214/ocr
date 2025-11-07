"""
Multi-page Invoice Merging Module
Merges multi-page invoices with header deduplication and footer verification
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher
from loguru import logger
import re


@dataclass
class InvoicePage:
    """Single invoice page data"""
    page_number: int
    text: str
    extracted_data: Dict[str, Any]
    header_text: str
    footer_text: str
    line_items: List[Dict[str, Any]]


class InvoiceMerger:
    """Merge multi-page invoices intelligently"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.merge_config = config.get('invoice_merging', {})
        self.max_pages = self.merge_config.get('max_pages_per_invoice', 20)
        self.header_threshold = self.merge_config.get('header_similarity_threshold', 0.85)
        self.footer_fields = self.merge_config.get('footer_verification_fields', ['total', 'invoice_number'])
    
    def merge_pages(self, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Merge multiple pages into a single invoice"""
        
        if not pages:
            return {}
        
        if len(pages) == 1:
            return pages[0]
        
        logger.info(f"Merging {len(pages)} invoice pages")
        
        # Convert to InvoicePage objects
        invoice_pages = []
        for i, page_data in enumerate(pages):
            invoice_page = self._create_invoice_page(i + 1, page_data)
            invoice_pages.append(invoice_page)
        
        # Group pages by invoice
        invoice_groups = self._group_pages(invoice_pages)
        
        # Merge each group
        merged_invoices = []
        for group in invoice_groups:
            merged = self._merge_invoice_group(group)
            merged_invoices.append(merged)
        
        # Return first merged invoice (or all if multiple)
        return merged_invoices[0] if len(merged_invoices) == 1 else {'invoices': merged_invoices}
    
    def _create_invoice_page(self, page_num: int, page_data: Dict[str, Any]) -> InvoicePage:
        """Create InvoicePage from extracted data"""
        
        text = page_data.get('text', '')
        extracted = page_data.get('extracted_data', {})
        
        # Extract header (first ~20% of text)
        lines = text.split('\n')
        header_lines = int(len(lines) * 0.2)
        header_text = '\n'.join(lines[:header_lines])
        
        # Extract footer (last ~10% of text)
        footer_lines = int(len(lines) * 0.1)
        footer_text = '\n'.join(lines[-footer_lines:]) if footer_lines > 0 else ''
        
        # Get line items
        line_items = extracted.get('line_items', [])
        
        return InvoicePage(
            page_number=page_num,
            text=text,
            extracted_data=extracted,
            header_text=header_text,
            footer_text=footer_text,
            line_items=line_items
        )
    
    def _group_pages(self, pages: List[InvoicePage]) -> List[List[InvoicePage]]:
        """Group pages that belong to the same invoice"""
        
        if not pages:
            return []
        
        groups = []
        current_group = [pages[0]]
        
        for i in range(1, len(pages)):
            current_page = pages[i]
            previous_page = pages[i - 1]
            
            # Check if pages belong together
            if self._pages_belong_together(previous_page, current_page):
                current_group.append(current_page)
            else:
                # Start new group
                groups.append(current_group)
                current_group = [current_page]
        
        # Add last group
        if current_group:
            groups.append(current_group)
        
        logger.info(f"Grouped {len(pages)} pages into {len(groups)} invoice(s)")
        return groups
    
    def _pages_belong_together(self, page1: InvoicePage, page2: InvoicePage) -> bool:
        """Determine if two pages belong to the same invoice"""
        
        # Strategy 1: Check header similarity
        header_similarity = self._calculate_similarity(page1.header_text, page2.header_text)
        
        if header_similarity >= self.header_threshold:
            logger.debug(f"Pages {page1.page_number} and {page2.page_number} matched by header (similarity: {header_similarity:.2f})")
            return True
        
        # Strategy 2: Check invoice number
        inv_num1 = page1.extracted_data.get('invoice_number')
        inv_num2 = page2.extracted_data.get('invoice_number')
        
        if inv_num1 and inv_num2 and inv_num1 == inv_num2:
            logger.debug(f"Pages {page1.page_number} and {page2.page_number} matched by invoice number")
            return True
        
        # Strategy 3: Check for continuation indicators
        if self._has_continuation_indicator(page1.text):
            logger.debug(f"Page {page1.page_number} has continuation indicator")
            return True
        
        # Strategy 4: Check page numbering
        if self._has_page_numbers(page1.text, page2.text):
            logger.debug(f"Pages {page1.page_number} and {page2.page_number} matched by page numbering")
            return True
        
        return False
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using SequenceMatcher"""
        return SequenceMatcher(None, text1, text2).ratio()
    
    def _has_continuation_indicator(self, text: str) -> bool:
        """Check if page has continuation indicators"""
        indicators = [
            r'continued\s+on\s+next\s+page',
            r'continued\s+\.\.\.',
            r'\(continued\)',
            r'page\s+\d+\s+of\s+\d+',
        ]
        
        for pattern in indicators:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
    
    def _has_page_numbers(self, text1: str, text2: str) -> bool:
        """Check if texts have sequential page numbers"""
        
        # Look for "Page X of Y" patterns
        pattern = re.compile(r'page\s+(\d+)\s+of\s+(\d+)', re.IGNORECASE)
        
        match1 = pattern.search(text1)
        match2 = pattern.search(text2)
        
        if match1 and match2:
            page1 = int(match1.group(1))
            page2 = int(match2.group(1))
            
            # Check if sequential
            if page2 == page1 + 1:
                return True
        
        return False
    
    def _merge_invoice_group(self, pages: List[InvoicePage]) -> Dict[str, Any]:
        """Merge a group of pages into a single invoice"""
        
        if not pages:
            return {}
        
        if len(pages) == 1:
            return pages[0].extracted_data
        
        # Start with first page as base
        merged = pages[0].extracted_data.copy()
        
        # Merge line items from all pages
        all_line_items = []
        for page in pages:
            all_line_items.extend(page.line_items)
        
        merged['line_items'] = all_line_items
        
        # Use header from first page
        merged['header_page'] = 1
        
        # Use footer from last page (contains final totals)
        last_page = pages[-1]
        
        # Update totals from last page
        if 'total' in last_page.extracted_data:
            merged['total'] = last_page.extracted_data['total']
        if 'subtotal' in last_page.extracted_data:
            merged['subtotal'] = last_page.extracted_data['subtotal']
        if 'tax' in last_page.extracted_data:
            merged['tax'] = last_page.extracted_data['tax']
        
        # Verify footer consistency
        footer_verified = self._verify_footer(pages)
        merged['footer_verified'] = footer_verified
        
        # Add metadata
        merged['total_pages'] = len(pages)
        merged['page_numbers'] = [p.page_number for p in pages]
        
        # Recalculate totals if needed
        if all_line_items:
            calculated_subtotal = sum(item.get('amount', 0) for item in all_line_items)
            merged['calculated_subtotal'] = calculated_subtotal
            
            # Verify against extracted total
            extracted_subtotal = merged.get('subtotal', 0)
            if extracted_subtotal:
                difference = abs(calculated_subtotal - extracted_subtotal)
                merged['subtotal_verified'] = difference < 0.01  # Within 1 cent
        
        logger.info(f"Merged {len(pages)} pages into single invoice")
        return merged
    
    def _verify_footer(self, pages: List[InvoicePage]) -> bool:
        """Verify footer consistency across pages"""
        
        if len(pages) < 2:
            return True
        
        # Check if critical fields are consistent
        first_page = pages[0].extracted_data
        last_page = pages[-1].extracted_data
        
        for field in self.footer_fields:
            val1 = first_page.get(field)
            val2 = last_page.get(field)
            
            if val1 and val2 and val1 != val2:
                logger.warning(f"Footer field '{field}' mismatch: {val1} vs {val2}")
                return False
        
        return True
    
    def split_by_invoice_number(self, pages: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Split pages by invoice number"""
        
        invoices = {}
        
        for page in pages:
            inv_num = page.get('extracted_data', {}).get('invoice_number', 'unknown')
            
            if inv_num not in invoices:
                invoices[inv_num] = []
            
            invoices[inv_num].append(page)
        
        return invoices
    
    def validate_merged_invoice(self, merged: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate merged invoice for completeness and consistency"""
        
        errors = []
        
        # Check required fields
        required_fields = ['invoice_number', 'total', 'line_items']
        for field in required_fields:
            if field not in merged or not merged[field]:
                errors.append(f"Missing required field: {field}")
        
        # Check line items
        line_items = merged.get('line_items', [])
        if not line_items:
            errors.append("No line items found")
        
        # Check total calculation
        if 'calculated_subtotal' in merged and 'subtotal_verified' in merged:
            if not merged['subtotal_verified']:
                errors.append("Subtotal verification failed")
        
        # Check footer verification
        if 'footer_verified' in merged and not merged['footer_verified']:
            errors.append("Footer verification failed")
        
        is_valid = len(errors) == 0
        
        if is_valid:
            logger.info("Merged invoice validation passed")
        else:
            logger.warning(f"Merged invoice validation failed: {errors}")
        
        return is_valid, errors


class PostProcessor:
    """Advanced post-processing for extracted data"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.merger = InvoiceMerger(config)
    
    def process(self, results: List[Dict[str, Any]], document_type: str) -> Dict[str, Any]:
        """Apply post-processing based on document type"""
        
        if document_type == 'invoice' and len(results) > 1:
            # Merge multi-page invoices
            return self.merger.merge_pages(results)
        
        elif len(results) == 1:
            return results[0]
        
        else:
            # Return all results
            return {'documents': results}
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters
        text = re.sub(r'[^\w\s\-.,;:!?()$€£¥@#%&*+=<>[\]{}|/\\]', '', text)
        
        # Normalize line breaks
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        return text.strip()
    
    def normalize_dates(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize date formats"""
        
        date_fields = ['invoice_date', 'due_date', 'date_of_birth', 'issue_date', 'expiry_date']
        
        for field in date_fields:
            if field in data and data[field]:
                normalized = self._normalize_date(data[field])
                if normalized:
                    data[field] = normalized
        
        return data
    
    def _normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize a single date string to ISO format"""
        from datetime import datetime
        
        # Try common date formats
        formats = [
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%Y-%m-%d',
            '%m-%d-%Y',
            '%d-%m-%Y',
            '%B %d, %Y',
            '%b %d, %Y',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        return None
    
    def validate_amounts(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and correct monetary amounts"""
        
        # Check if subtotal + tax = total
        subtotal = data.get('subtotal', 0)
        tax = data.get('tax', 0)
        total = data.get('total', 0)
        
        if subtotal and tax and total:
            calculated_total = subtotal + tax
            difference = abs(calculated_total - total)
            
            if difference < 0.01:  # Within 1 cent
                data['amount_validation'] = 'passed'
            else:
                data['amount_validation'] = 'failed'
                data['amount_discrepancy'] = difference
                logger.warning(f"Amount validation failed: difference of {difference}")
        
        return data

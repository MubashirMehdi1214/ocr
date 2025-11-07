"""
Structured JSON Extraction Module
Extracts structured data from OCR text based on document type
"""

import re
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from loguru import logger


@dataclass
class InvoiceData:
    """Structured invoice data"""
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_address: Optional[str] = None
    vendor_tax_id: Optional[str] = None
    customer_name: Optional[str] = None
    customer_address: Optional[str] = None
    customer_tax_id: Optional[str] = None
    line_items: List[Dict[str, Any]] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    currency: Optional[str] = None
    payment_terms: Optional[str] = None
    notes: Optional[str] = None
    
    def __post_init__(self):
        if self.line_items is None:
            self.line_items = []
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class IdentityCardData:
    """Structured identity card data"""
    document_type: Optional[str] = None
    document_number: Optional[str] = None
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    issue_date: Optional[str] = None
    expiry_date: Optional[str] = None
    issuing_authority: Optional[str] = None
    address: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


class JSONExtractor:
    """Extract structured JSON from OCR text"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.extraction_config = config.get('extraction', {})
        
        # Compile regex patterns
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile common regex patterns"""
        self.patterns = {
            'invoice_number': [
                r'invoice\s*#?\s*:?\s*([A-Z0-9\-]+)',
                r'inv\s*#?\s*:?\s*([A-Z0-9\-]+)',
                r'bill\s*#?\s*:?\s*([A-Z0-9\-]+)',
            ],
            'date': [
                r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',
                r'((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},?\s+\d{4})',
            ],
            'amount': [
                r'\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
                r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:USD|EUR|GBP)',
            ],
            'email': [
                r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
            ],
            'phone': [
                r'(\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})',
            ],
            'tax_id': [
                r'tax\s*id\s*:?\s*([A-Z0-9\-]+)',
                r'ein\s*:?\s*(\d{2}-\d{7})',
                r'vat\s*:?\s*([A-Z0-9]+)',
            ],
        }
        
        # Compile all patterns
        for key, patterns in self.patterns.items():
            self.patterns[key] = [re.compile(p, re.IGNORECASE) for p in patterns]
    
    def extract_invoice(self, text: str, confidence_scores: Optional[Dict] = None) -> InvoiceData:
        """Extract invoice data from text"""
        invoice = InvoiceData()
        
        # Extract invoice number
        invoice.invoice_number = self._extract_field(text, 'invoice_number')
        
        # Extract dates
        dates = self._extract_all_dates(text)
        if dates:
            invoice.invoice_date = dates[0] if len(dates) > 0 else None
            invoice.due_date = dates[1] if len(dates) > 1 else None
        
        # Extract vendor information
        invoice.vendor_name = self._extract_vendor_name(text)
        invoice.vendor_address = self._extract_address(text, 'vendor')
        invoice.vendor_tax_id = self._extract_field(text, 'tax_id')
        
        # Extract customer information
        invoice.customer_name = self._extract_customer_name(text)
        invoice.customer_address = self._extract_address(text, 'customer')
        
        # Extract line items
        invoice.line_items = self._extract_line_items(text)
        
        # Extract amounts
        amounts = self._extract_amounts(text)
        invoice.subtotal = amounts.get('subtotal')
        invoice.tax = amounts.get('tax')
        invoice.total = amounts.get('total')
        invoice.currency = amounts.get('currency', 'USD')
        
        # Extract payment terms
        invoice.payment_terms = self._extract_payment_terms(text)
        
        logger.info(f"Extracted invoice data: {invoice.invoice_number}")
        return invoice
    
    def extract_identity_card(self, text: str, confidence_scores: Optional[Dict] = None) -> IdentityCardData:
        """Extract identity card data from text"""
        id_card = IdentityCardData()
        
        # Extract document type
        id_card.document_type = self._extract_document_type(text)
        
        # Extract document number
        id_card.document_number = self._extract_document_number(text)
        
        # Extract name
        id_card.full_name = self._extract_full_name(text)
        first, last = self._split_name(id_card.full_name)
        id_card.first_name = first
        id_card.last_name = last
        
        # Extract dates
        dates = self._extract_all_dates(text)
        id_card.date_of_birth = self._find_dob(text, dates)
        id_card.issue_date = self._find_issue_date(text, dates)
        id_card.expiry_date = self._find_expiry_date(text, dates)
        
        # Extract other fields
        id_card.gender = self._extract_gender(text)
        id_card.nationality = self._extract_nationality(text)
        id_card.address = self._extract_address(text, 'holder')
        
        logger.info(f"Extracted ID card data: {id_card.document_number}")
        return id_card
    
    def _extract_field(self, text: str, field_type: str) -> Optional[str]:
        """Extract a field using regex patterns"""
        patterns = self.patterns.get(field_type, [])
        
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_all_dates(self, text: str) -> List[str]:
        """Extract all dates from text"""
        dates = []
        
        for pattern in self.patterns['date']:
            matches = pattern.findall(text)
            dates.extend(matches)
        
        return dates
    
    def _extract_amounts(self, text: str) -> Dict[str, Any]:
        """Extract monetary amounts"""
        amounts = {}
        
        # Look for total
        total_patterns = [
            r'total\s*:?\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'amount\s+due\s*:?\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        ]
        
        for pattern in total_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amounts['total'] = float(match.group(1).replace(',', ''))
                break
        
        # Look for subtotal
        subtotal_patterns = [
            r'subtotal\s*:?\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        ]
        
        for pattern in subtotal_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amounts['subtotal'] = float(match.group(1).replace(',', ''))
                break
        
        # Look for tax
        tax_patterns = [
            r'tax\s*:?\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'vat\s*:?\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        ]
        
        for pattern in tax_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amounts['tax'] = float(match.group(1).replace(',', ''))
                break
        
        # Detect currency
        if '$' in text or 'USD' in text:
            amounts['currency'] = 'USD'
        elif '€' in text or 'EUR' in text:
            amounts['currency'] = 'EUR'
        elif '£' in text or 'GBP' in text:
            amounts['currency'] = 'GBP'
        
        return amounts
    
    def _extract_line_items(self, text: str) -> List[Dict[str, Any]]:
        """Extract line items from invoice"""
        line_items = []
        
        # Look for table-like structures
        lines = text.split('\n')
        
        # Simple heuristic: lines with quantity, description, and amount
        item_pattern = re.compile(
            r'(\d+)\s+(.+?)\s+\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            re.IGNORECASE
        )
        
        for line in lines:
            match = item_pattern.search(line)
            if match:
                quantity = int(match.group(1))
                description = match.group(2).strip()
                amount = float(match.group(3).replace(',', ''))
                
                line_items.append({
                    'quantity': quantity,
                    'description': description,
                    'unit_price': amount / quantity if quantity > 0 else amount,
                    'amount': amount
                })
        
        return line_items
    
    def _extract_vendor_name(self, text: str) -> Optional[str]:
        """Extract vendor name"""
        # Usually at the top of the invoice
        lines = text.split('\n')
        
        # Look for "from:" or vendor-related keywords
        for i, line in enumerate(lines[:10]):  # Check first 10 lines
            if re.search(r'from\s*:', line, re.IGNORECASE):
                if i + 1 < len(lines):
                    return lines[i + 1].strip()
            
            # First non-empty line might be vendor name
            if line.strip() and not re.search(r'invoice|bill|date', line, re.IGNORECASE):
                return line.strip()
        
        return None
    
    def _extract_customer_name(self, text: str) -> Optional[str]:
        """Extract customer name"""
        # Look for "to:" or "bill to:"
        patterns = [
            r'(?:bill\s+)?to\s*:\s*(.+)',
            r'customer\s*:\s*(.+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_address(self, text: str, entity_type: str) -> Optional[str]:
        """Extract address for vendor/customer"""
        # This is a simplified version
        # In production, use more sophisticated address parsing
        
        lines = text.split('\n')
        address_lines = []
        
        # Look for address patterns (street, city, state, zip)
        address_pattern = re.compile(
            r'\d+\s+[A-Za-z\s]+(?:street|st|avenue|ave|road|rd|boulevard|blvd)',
            re.IGNORECASE
        )
        
        for line in lines:
            if address_pattern.search(line):
                # Found start of address, collect next few lines
                idx = lines.index(line)
                address_lines = lines[idx:idx+3]
                break
        
        return '\n'.join(address_lines) if address_lines else None
    
    def _extract_payment_terms(self, text: str) -> Optional[str]:
        """Extract payment terms"""
        patterns = [
            r'payment\s+terms\s*:\s*(.+)',
            r'due\s+in\s+(\d+\s+days)',
            r'net\s+(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_document_type(self, text: str) -> Optional[str]:
        """Extract document type from ID card"""
        doc_types = {
            'passport': r'passport',
            'driver_license': r'driver[\'s\s]+license',
            'id_card': r'identity\s+card|id\s+card',
            'national_id': r'national\s+id',
        }
        
        for doc_type, pattern in doc_types.items():
            if re.search(pattern, text, re.IGNORECASE):
                return doc_type
        
        return None
    
    def _extract_document_number(self, text: str) -> Optional[str]:
        """Extract document number"""
        patterns = [
            r'(?:document|id|passport|license)\s+(?:no|number|#)\s*:?\s*([A-Z0-9\-]+)',
            r'([A-Z]{1,2}\d{6,9})',  # Common ID format
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_full_name(self, text: str) -> Optional[str]:
        """Extract full name"""
        patterns = [
            r'name\s*:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
            r'([A-Z][a-z]+\s+[A-Z][a-z]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _split_name(self, full_name: Optional[str]) -> tuple:
        """Split full name into first and last"""
        if not full_name:
            return None, None
        
        parts = full_name.split()
        if len(parts) >= 2:
            return parts[0], ' '.join(parts[1:])
        elif len(parts) == 1:
            return parts[0], None
        
        return None, None
    
    def _find_dob(self, text: str, dates: List[str]) -> Optional[str]:
        """Find date of birth from dates"""
        # Look for DOB label
        dob_pattern = re.compile(r'(?:dob|date\s+of\s+birth)\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', re.IGNORECASE)
        match = dob_pattern.search(text)
        if match:
            return match.group(1)
        
        return dates[0] if dates else None
    
    def _find_issue_date(self, text: str, dates: List[str]) -> Optional[str]:
        """Find issue date"""
        issue_pattern = re.compile(r'(?:issue|issued)\s+(?:date|on)\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', re.IGNORECASE)
        match = issue_pattern.search(text)
        if match:
            return match.group(1)
        
        return dates[1] if len(dates) > 1 else None
    
    def _find_expiry_date(self, text: str, dates: List[str]) -> Optional[str]:
        """Find expiry date"""
        expiry_pattern = re.compile(r'(?:expiry|expires|expiration)\s+(?:date|on)\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', re.IGNORECASE)
        match = expiry_pattern.search(text)
        if match:
            return match.group(1)
        
        return dates[2] if len(dates) > 2 else None
    
    def _extract_gender(self, text: str) -> Optional[str]:
        """Extract gender"""
        gender_pattern = re.compile(r'(?:sex|gender)\s*:?\s*(m|f|male|female)', re.IGNORECASE)
        match = gender_pattern.search(text)
        if match:
            gender = match.group(1).lower()
            return 'M' if gender in ['m', 'male'] else 'F'
        
        return None
    
    def _extract_nationality(self, text: str) -> Optional[str]:
        """Extract nationality"""
        nationality_pattern = re.compile(r'nationality\s*:?\s*([A-Za-z]+)', re.IGNORECASE)
        match = nationality_pattern.search(text)
        if match:
            return match.group(1).strip()
        
        return None
    
    def extract(self, text: str, document_type: str, confidence_scores: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract structured data based on document type"""
        
        if document_type == 'invoice':
            data = self.extract_invoice(text, confidence_scores)
            return data.to_dict()
        
        elif document_type == 'identity_card':
            data = self.extract_identity_card(text, confidence_scores)
            return data.to_dict()
        
        else:
            # Generic extraction
            return {
                'text': text,
                'document_type': document_type,
                'extracted_at': datetime.now().isoformat()
            }
    
    def to_json(self, data: Dict[str, Any], pretty: bool = True) -> str:
        """Convert extracted data to JSON string"""
        if pretty:
            return json.dumps(data, indent=2, ensure_ascii=False)
        return json.dumps(data, ensure_ascii=False)

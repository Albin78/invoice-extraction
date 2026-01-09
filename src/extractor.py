import re
from datetime import datetime

class FieldExtractor:
    def __init__(self):
        # Month mapping for validation and conversion
        self.month_mapping = {
            "january": "01", "jan": "01",
            "february": "02", "feb": "02",
            "march": "03", "mar": "03",
            "april": "04", "apr": "04",
            "may": "05",
            "june": "06", "jun": "06",
            "july": "07", "jul": "07",
            "august": "08", "aug": "08",
            "september": "09", "sep": "09", "sept": "09",
            "october": "10", "oct": "10",
            "november": "11", "nov": "11",
            "december": "12", "dec": "12"
        }
        
        self.patterns = {
            "invoice_number": [
                # Priority 1: Labeled invoice numbers (Invoice No: INV-xxx, Invoice Number: INV-xxx)
                # Supports alphanumeric: INV-257-MAR-47, INV-257-47-MRA
                r"(?:invoice|inv)\s*(?:no|number|num|#)\s*[:;.]?\s*(INV[-\s]+[\w.-]+(?:[-\s]+[\w.-]+)*)",
                r"(?:invoice|inv)\s*(?:no|number|num|#)\s*[:;.]?\s*([A-Z0-9]+[-\s]*[\w.-]+)",
                
                # Priority 2: Standalone INV patterns (direct INV-xxx without label)
                # Supports: INV-257-MAR-47, INV-678-25677, INV-2843.6632
                r"\b(INV[-\s]+[\w.-]+(?:[-\s]+[\w.-]+)*)\b",
                
                # Priority 3: Generic invoice/inv followed by value (NOT standalone "INVOICE")
                # Must be followed by colon/separator and actual identifier
                r"(?:invoice|inv)\s*[:;.]\s*([A-Z0-9][\w.-]+)",
                
                # Priority 4: Fallback patterns
                r"(?:bill|receipt)\s*(?:no|number|#)\s*[:;.]?\s*([\w.-]+)"
            ],
            "date": [
                # Purchase Date / Purchased Date variations (with or without separators)
                r"purchase[d]?\s*date\s*[:;.]?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",
                r"purchase[d]?\s*date\s*[:;.]?\s*(\d{1,2}[\s/-][A-Za-z]+[\s/-]\d{2,4})",
                r"purchase[d]?\s*date\s*[:;.]?\s*(\d{1,2}[\s/-]\d{1,2}[\s/-]\d{2,4})",
                # Date of Purchase variations
                r"date\s*of\s*purchase\s*[:;.]?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",
                r"date\s*of\s*purchase\s*[:;.]?\s*(\d{1,2}[\s/-][A-Za-z]+[\s/-]\d{2,4})",
                r"date\s*of\s*purchase\s*[:;.]?\s*(\d{1,2}[\s/-]\d{1,2}[\s/-]\d{2,4})",
                # Generic Date field (with or without separators)
                r"(?:^|\n|\s)date\s*[:;.]?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",
                r"(?:^|\n|\s)date\s*[:;.]?\s*(\d{1,2}[\s/-][A-Za-z]+[\s/-]\d{2,4})",
                # Standard DD/MM/YYYY or DD-MM-YYYY (standalone)
                r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b"
            ],
            "customer_name": [
                # Customer Name variations (with or without separators)
                r"customer\s*name\s*[:;.]?\s*([^\n]+)",
                r"customer\s*[:;.]?\s*([A-Za-z][^\n]+)",
                # Name of Customer
                r"name\s*of\s*customer\s*[:;.]?\s*([^\n]+)",
                # Bill To / Sold To variations
                r"bill\s*to\s*[:;.]?\s*([A-Za-z][^\n]+)",
                r"sold\s*to\s*[:;.]?\s*([A-Za-z][^\n]+)",
                # Just "Name" field (more generic, use as last resort)
                r"(?:^|\n)name\s*[:;.]?\s*([A-Za-z][^\n]+)"
            ]
        }

    def convert_date_format(self, date_str):
        """
        Convert date from formats like '15 November 2022' or '15-November-2022' 
        to '15-11-2022' format
        """
        date_str = date_str.strip()
        
        # Try to parse different date formats
        # Format: "15 November 2022" or "November 15, 2022"
        patterns = [
            (r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", lambda m: (m.group(1), m.group(2), m.group(3))),
            (r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", lambda m: (m.group(2), m.group(1), m.group(3))),
            (r"(\d{1,2})[\s/-]([A-Za-z]+)[\s/-](\d{2,4})", lambda m: (m.group(1), m.group(2), m.group(3)))
        ]
        
        for pattern, extractor in patterns:
            match = re.match(pattern, date_str, re.IGNORECASE)
            if match:
                day, month_str, year = extractor(match)
                
                # Validate and convert month
                month_lower = month_str.lower()
                if month_lower not in self.month_mapping:
                    raise ValueError(f"Invalid month detected: '{month_str}'. Please provide a valid month name.")
                
                month_num = self.month_mapping[month_lower]
                
                # Ensure day is 2 digits
                day = day.zfill(2)
                
                # Ensure year is 4 digits
                if len(year) == 2:
                    year = "20" + year
                
                return f"{day}-{month_num}-{year}"
        
        # If already in DD/MM/YYYY or DD-MM-YYYY format, just return it
        if re.match(r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", date_str):
            parts = re.split(r"[/-]", date_str)
            day = parts[0].zfill(2)
            month = parts[1].zfill(2)
            year = parts[2] if len(parts[2]) == 4 else "20" + parts[2]
            return f"{day}-{month}-{year}"
        
        return date_str

    def clean_extracted_value(self, value, field_type="general"):
        """Clean extracted values by removing unwanted trailing text and characters"""
        if not value:
            return value
        
        value = value.strip(" :;.,\n\r\t")
        
        if field_type == "customer_name":
            # Remove common trailing patterns that might be captured
            # Stop at common field labels that might appear after the name
            stop_words = [
                "product", "service", "description", "qty", "quantity", 
                "price", "rate", "unit", "amount", "total", "invoice", 
                "date", "address", "phone", "email", "items", "id", "hsn", "tax"
            ]
            value_lower = value.lower()
            for word in stop_words:
                # Use regex for word boundary to avoid partial matches (e.g., "address" in "Address")
                # and to handle variations more robustly
                pattern = r"\b" + re.escape(word) + r"\b"
                match = re.search(pattern, value_lower)
                if match:
                    idx = match.start()
                    if idx > 0:  # Found and not at the start
                        value = value[:idx].strip(" :;.,\n\r\t")
                        value_lower = value.lower() # Update lower value for subsequent checks
        
        return value
    
    def is_valid_invoice_number(self, value):
        """
        Validate if the extracted value is a valid invoice number.
        Filters out headings like 'INVOICE' or OCR errors like 'OICE'.
        Supports alphanumeric formats like INV-257-MAR-47.
        """
        if not value:
            return False
        
        value_upper = value.upper().strip()
        
        # Exclude standalone headings or partial OCR errors
        invalid_values = [
            "INVOICE", "INV", "OICE", "NVOICE", "INVOIC",
            "BILL", "RECEIPT", "TAX", "TOTAL"
        ]
        
        if value_upper in invalid_values:
            return False
        
        # Valid invoice number should have at least one of:
        # - A hyphen (e.g., INV-123, INV-257-MAR-47)
        # - A digit (e.g., INV123 or 12345)
        # - Alphanumeric combination (e.g., ABC123)
        
        has_hyphen = "-" in value
        has_digit = any(char.isdigit() for char in value)
        has_letter = any(char.isalpha() for char in value.replace("INV", "").replace("inv", ""))
        
        # If it starts with INV, it must have hyphen AND (digit OR letter after INV)
        if value_upper.startswith("INV"):
            # Remove "INV" prefix and check remaining content
            remaining = value[3:].replace("-", "").replace(" ", "").strip()
            
            if not remaining:  # Just "INV" with no content
                return False
            
            # Must have at least one digit OR letter in the remaining part
            remaining_has_digit = any(char.isdigit() for char in remaining)
            remaining_has_letter = any(char.isalpha() for char in remaining)
            
            if not (remaining_has_digit or remaining_has_letter):
                return False
            
            # Must be more than just "INV" or "INV-"
            if len(remaining) < 2:
                return False
        
        # General rule: must have at least one digit OR alphanumeric with sufficient length
        if not has_digit and len(value) < 5:
            return False
        
        return True
    
    def extract(self, text_list):
        extracted = {
            "Customer Name": None,
            "Purchase Date": None,
            "Invoice Number": None
        }
        
        error_messages = []

        # 1. Iterate through list to find structured matches (line by line)
        for text in text_list:
            text = text.strip()
            if not text:
                continue
                
            # Convert to lowercase for matching to reduce case-sensitivity issues
            text_lower = text.lower()
            
            # Check for Invoice Number
            if not extracted["Invoice Number"]:
                for p in self.patterns["invoice_number"]:
                    match = re.search(p, text_lower, re.IGNORECASE)
                    if match:
                        # Extract from original text to preserve case
                        original_match = re.search(p, text, re.IGNORECASE)
                        if original_match:
                            inv_num = original_match.group(1).strip(" :;.")
                            
                            # Validate invoice number (exclude headings like "INVOICE")
                            if not self.is_valid_invoice_number(inv_num):
                                continue  # Skip this match, try next pattern
                            
                            # Clean up spaces in invoice number (e.g., "INV 123" -> "INV-123")
                            inv_num = re.sub(r"(INV)\s+(\d)", r"\1-\2", inv_num, flags=re.IGNORECASE)
                            extracted["Invoice Number"] = inv_num
                            break
            
            # Check for Date
            if not extracted["Purchase Date"]:
                for p in self.patterns["date"]:
                    match = re.search(p, text_lower, re.IGNORECASE)
                    if match:
                        # Extract from original text to preserve case
                        original_match = re.search(p, text, re.IGNORECASE)
                        if original_match:
                            raw_date = original_match.group(1).strip(" :;.")
                            try:
                                # Convert date format
                                extracted["Purchase Date"] = self.convert_date_format(raw_date)
                            except ValueError as e:
                                error_messages.append(str(e))
                                extracted["Purchase Date"] = raw_date  # Keep original if conversion fails
                            break

            # Check for Customer Name
            if not extracted["Customer Name"]:
                for p in self.patterns["customer_name"]:
                    match = re.search(p, text_lower, re.IGNORECASE)
                    if match:
                        # Extract from original text to preserve case
                        original_match = re.search(p, text, re.IGNORECASE)
                        if original_match:
                            customer_name = original_match.group(1).strip(" :;.")
                            customer_name = self.clean_extracted_value(customer_name, "customer_name")
                            if customer_name:  # Only set if not empty after cleaning
                                extracted["Customer Name"] = customer_name
                                break

        # 2. Fallback: If any field is still None, try searching in concatenated text
        if None in extracted.values():
            full_text = " ".join(text_list)
            full_text_lower = full_text.lower()
            
            # Fallback for Invoice Number
            if not extracted["Invoice Number"]:
                for p in self.patterns["invoice_number"]:
                    match = re.search(p, full_text_lower, re.IGNORECASE)
                    if match:
                        original_match = re.search(p, full_text, re.IGNORECASE)
                        if original_match:
                            inv_num = original_match.group(1).strip(" :;.")
                            
                            # Validate invoice number
                            if not self.is_valid_invoice_number(inv_num):
                                continue
                            
                            inv_num = re.sub(r"(INV)\s+(\d)", r"\1-\2", inv_num, flags=re.IGNORECASE)
                            extracted["Invoice Number"] = inv_num
                            break
            
            # Fallback for Date
            if not extracted["Purchase Date"]:
                for p in self.patterns["date"]:
                    match = re.search(p, full_text_lower, re.IGNORECASE)
                    if match:
                        original_match = re.search(p, full_text, re.IGNORECASE)
                        if original_match:
                            raw_date = original_match.group(1).strip(" :;.")
                            try:
                                extracted["Purchase Date"] = self.convert_date_format(raw_date)
                            except ValueError as e:
                                error_messages.append(str(e))
                                extracted["Purchase Date"] = raw_date
                            break
            
            # Fallback for Customer Name
            if not extracted["Customer Name"]:
                for p in self.patterns["customer_name"]:
                    match = re.search(p, full_text_lower, re.IGNORECASE)
                    if match:
                        original_match = re.search(p, full_text, re.IGNORECASE)
                        if original_match:
                            customer_name = original_match.group(1).strip(" :;.")
                            customer_name = self.clean_extracted_value(customer_name, "customer_name")
                            if customer_name:
                                extracted["Customer Name"] = customer_name
                                break

        # Add error messages to the result if any
        if error_messages:
            extracted["errors"] = error_messages

        return extracted

"""
Data Export Layer - Handles exporting scan results to different formats
"""

import os
import logging
import csv
import json
from typing import Dict, List, Optional
from datetime import datetime

# Import third-party libraries for specific file formats
try:
    import openpyxl
    import openpyxl.styles
    from openpyxl import Workbook
    from openpyxl.worksheet.worksheet import Worksheet
    EXCEL_AVAILABLE = True
except ImportError:
    openpyxl = None
    Workbook = None
    Worksheet = None
    EXCEL_AVAILABLE = False

try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    FPDF = None
    PDF_AVAILABLE = False

from colorama import Fore

logger = logging.getLogger(__name__)

class DataExportLayer:
    """
    Handles exporting scan results to various formats (Excel, CSV, PDF, JSON).
    """

    def __init__(self):
        """Initialize the data export layer."""
        self.export_dir = "scan_results"

        # Create export directory if it doesn't exist
        if not os.path.exists(self.export_dir):
            try:
                os.makedirs(self.export_dir)
            except OSError as e:
                logger.error(f"Error creating export directory: {e}")
                # Fallback to current directory
                self.export_dir = ""

    def _prepare_data(self, scan_results: Dict[int, Dict], host: str) -> List[List[str]]:
        """
        Prepare scan data for export.

        Args:
            scan_results: Dictionary of open ports and their data including service and banner info
            host: The hostname or IP address scanned

        Returns:
            List[List[str]]: List of rows for export
        """
        # Create header row
        data = [["Host", "Port", "Status", "Service", "Version", "Server", "Banner", "SSL Certificate", "Scan Date"]]

        # Add scan timestamp
        scan_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Add data rows
        for port, port_data in scan_results.items():
            service = port_data.get("service", "")
            version = port_data.get("version", "")
            server = port_data.get("server", "")
            banner = port_data.get("banner", "")

            # Clean and truncate long banners
            banner = banner.replace('\r\n', ' | ').replace('\n', ' | ').replace('\r', ' | ')
            if len(banner) > 500:
                banner = banner[:497] + "..."

            # Format SSL certificate information
            ssl_cert = port_data.get("ssl_cert", {})
            ssl_info = ""
            if ssl_cert and isinstance(ssl_cert, dict) and any(ssl_cert.values()):
                cert_details = []
                if ssl_cert.get("issued_to"):
                    cert_details.append(f"Issued To: {ssl_cert['issued_to']}")
                if ssl_cert.get("issued_by"):
                    cert_details.append(f"Issued By: {ssl_cert['issued_by']}")
                if ssl_cert.get("valid_from"):
                    cert_details.append(f"Valid From: {ssl_cert['valid_from']}")
                if ssl_cert.get("valid_until"):
                    cert_details.append(f"Valid Until: {ssl_cert['valid_until']}")
                if ssl_cert.get("version"):
                    cert_details.append(f"Version: {ssl_cert['version']}")

                ssl_info = ", ".join(cert_details)

            data.append([
                host, 
                str(port), 
                "Open", 
                service, 
                version, 
                server, 
                banner, 
                ssl_info, 
                scan_time
            ])

        return data

    def export_to_csv(self, scan_results: Dict[int, Dict], host: str, filename: Optional[str] = None) -> str:
        """
        Export scan results to CSV format.

        Args:
            scan_results: Dictionary of open ports and their detailed information
            host: The hostname or IP address scanned
            filename: Optional filename for the export

        Returns:
            str: Path to the exported file
        """
        try:
            # Generate filename if not provided
            if filename is None:
                filename = f"{host}_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            # Create full path
            filepath = os.path.join(self.export_dir, filename)

            # Prepare data
            data = self._prepare_data(scan_results, host)

            # Write to CSV
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerows(data)

            logger.info(f"Scan results exported to CSV: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            print(f"{Fore.RED}[ERROR] Failed to export to CSV: {e}")
            return ""

    def export_to_excel(self, scan_results: Dict[int, Dict], host: str, filename: Optional[str] = None) -> str:
        """
        Export scan results to Excel format.

        Args:
            scan_results: Dictionary of open ports and their detailed information
            host: The hostname or IP address scanned
            filename: Optional filename for the export

        Returns:
            str: Path to the exported file
        """
        if not EXCEL_AVAILABLE or openpyxl is None:
            logger.warning("Excel export not available. Install openpyxl package.")
            print(f"{Fore.YELLOW}[WARNING] Excel export not available. Install 'openpyxl' package.")
            return ""

        # Ensure the export directory exists
        os.makedirs(self.export_dir, exist_ok=True)

        try:
            # Generate filename if not provided
            if filename is None:
                filename = f"{host}_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

            # Create full path
            filepath = os.path.join(self.export_dir, filename)

            # Prepare data
            data = self._prepare_data(scan_results, host)

            # Create workbook and select active worksheet
            workbook = openpyxl.Workbook()
            worksheet = workbook.active
            worksheet.title = "Port_Scan_Results"

            # Add title and information
            title_cell = worksheet.cell(row=1, column=1)
            title_cell.value = f"Port Scan Results for {host}"
            date_cell = worksheet.cell(row=2, column=1)
            date_cell.value = f"Scan Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            # Start adding data rows from row 4
            start_row = 4

            # Add headers with styling
            header = data[0]
            for col_idx, header_title in enumerate(header, 1):
                header_cell = worksheet.cell(row=start_row, column=col_idx)
                header_cell.value = header_title
                try:
                    header_cell.font = openpyxl.styles.Font(bold=True)
                except Exception as e:
                    pass

            # Populate worksheet with data
            for row_index, data_row in enumerate(data[1:], start_row + 1):
                for col_index, value in enumerate(data_row, 1):
                    worksheet.cell(row=row_index, column=col_index).value = value

            # Autosize columns
            try:
                from openpyxl.utils import get_column_letter
                # Calculate the range of columns and rows with data
                max_row = len(data) + start_row - 1
                max_col = len(data[0]) if data else 0

                for col_idx in range(1, max_col + 1):
                    maximum_length = 0
                    col_letter = get_column_letter(col_idx)

                    # Check each cell in this column for content length
                    for row_idx in range(start_row, max_row + 1):
                        cell = worksheet.cell(row=row_idx, column=col_idx)
                        if cell.value:
                            maximum_length = max(maximum_length, len(str(cell.value)))

                    # Set column width with a minimum of 12 and maximum of 50 characters
                    worksheet.column_dimensions[col_letter].width = min(max(maximum_length + 2, 12), 50)
            except Exception as e:
                pass

            # Save the workbook
            workbook.save(filepath)

            logger.info(f"Scan results exported to Excel: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error exporting to Excel: {e}")
            print(f"{Fore.RED}[ERROR] Failed to export to Excel: {e}")
            return ""

    def export_to_pdf(self, scan_results: Dict[int, Dict], host: str, filename: Optional[str] = None) -> str:
        """
        Export scan results to PDF format.

        Args:
            scan_results: Dictionary of open ports and their detailed information
            host: The hostname or IP address scanned
            filename: Optional filename for the export

        Returns:
            str: Path to the exported file
        """
        if not PDF_AVAILABLE or FPDF is None:
            logger.warning("PDF export not available. Install fpdf package.")
            print(f"{Fore.YELLOW}[WARNING] PDF export not available. Install 'fpdf' package.")
            return ""

        try:
            # Ensure the export directory exists
            os.makedirs(self.export_dir, exist_ok=True)
            # Generate filename if not provided
            if filename is None:
                filename = f"{host}_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

            # Create full path
            filepath = os.path.join(self.export_dir, filename)

            # Prepare data
            data = self._prepare_data(scan_results, host)

            # Create PDF object
            pdf = FPDF()
            pdf.add_page()

            # Set font
            pdf.set_font("Arial", size=12)

            # Add title
            pdf.set_font("Arial", 'B', 16)
            pdf.cell(200, 10, f"Port Scan Results for {host}", ln=True, align='C')

            # Add scan timestamp
            pdf.set_font("Arial", size=10)
            pdf.cell(200, 10, f"Scan Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)

            # Add some space
            pdf.ln(10)

            # Select limited columns for PDF display
            # PDF has limited width, so we'll only include key information
            pdf_headers = ["Host", "Port", "Status", "Service", "Version", "Server"]
            pdf_column_indices = [data[0].index(header) for header in pdf_headers if header in data[0]]

            # Set table header
            pdf.set_font("Arial", 'B', 12)
            col_width = min(190 / len(pdf_column_indices), 36)
            row_height = 10

            # Add header row
            for idx in pdf_column_indices:
                pdf.cell(col_width, row_height, data[0][idx], border=1)
            pdf.ln(row_height)

            # Add data rows
            pdf.set_font("Arial", size=8)
            for row in data[1:]:
                for idx in pdf_column_indices:
                    # Truncate and clean text for PDF
                    text = str(row[idx]).replace('\r\n', ' ').replace('\n', ' ').replace('\r', ' ')
                    # Remove non-ASCII characters that might cause PDF issues
                    text = ''.join(char if ord(char) < 128 else '?' for char in text)
                    if len(text) > 40:
                        text = text[:37] + "..."
                    pdf.cell(col_width, row_height, text, border=1)
                pdf.ln(row_height)

            # Save the PDF
            pdf.output(filepath)

            logger.info(f"Scan results exported to PDF: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error exporting to PDF: {e}")
            print(f"{Fore.RED}[ERROR] Failed to export to PDF: {e}")
            return ""

    def export_to_json(self, scan_results: Dict[int, Dict], host: str, filename: Optional[str] = None) -> str:
        """
        Export scan results to JSON format.

        Args:
            scan_results: Dictionary of open ports and their detailed information
            host: The hostname or IP address scanned
            filename: Optional filename for the export

        Returns:
            str: Path to the exported file
        """
        try:
            # Generate filename if not provided
            if filename is None:
                filename = f"{host}_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

            # Create full path
            filepath = os.path.join(self.export_dir, filename)

            # Create export data structure
            export_data = {
                "scan_info": {
                    "host": host,
                    "scan_date": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    "total_open_ports": len(scan_results)
                },
                "open_ports": scan_results
            }

            # Write to JSON file
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(export_data, jsonfile, indent=2, default=str, ensure_ascii=False)

            logger.info(f"Scan results exported to JSON: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")
            print(f"{Fore.RED}[ERROR] Failed to export to JSON: {e}")
            return ""
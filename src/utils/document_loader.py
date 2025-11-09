"""
Document Loader for Financial Documents
Handles PDF and Excel file formats
"""
import os
from typing import List, Dict, Any
from pathlib import Path

import pandas as pd
from pypdf import PdfReader
from langchain.docstore.document import Document


class FinancialDocumentLoader:
    """
    Loader for financial documents supporting PDF and Excel formats.
    
    This loader extracts text and structured data from financial documents
    and converts them into a unified format for RAG processing.
    """
    
    def __init__(self, data_directory: str):
        """
        Initialize the document loader.
        
        Args:
            data_directory: Path to directory containing financial documents
        """
        self.data_directory = Path(data_directory)
        if not self.data_directory.exists():
            raise ValueError(f"Directory not found: {data_directory}")
    
    def load_pdf(self, file_path: Path) -> List[Document]:
        """
        Load and extract text from PDF files.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            List of Document objects with page-level content
        """
        documents = []
        
        try:
            reader = PdfReader(str(file_path))
            
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                
                if text.strip():  # Only add non-empty pages
                    doc = Document(
                        page_content=text,
                        metadata={
                            "source": file_path.name,
                            "page": page_num + 1,
                            "file_type": "pdf",
                            "total_pages": len(reader.pages)
                        }
                    )
                    documents.append(doc)
                    
            print(f"✓ Loaded {len(documents)} pages from {file_path.name}")
            
        except Exception as e:
            print(f"✗ Error loading PDF {file_path.name}: {str(e)}")
            
        return documents
    
    def load_excel(self, file_path: Path) -> List[Document]:
        """
        Load and extract data from Excel files.
        
        Converts each sheet into a structured text representation suitable
        for RAG retrieval.
        
        Args:
            file_path: Path to Excel file
            
        Returns:
            List of Document objects with sheet-level content
        """
        documents = []
        
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(file_path)
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                # Convert dataframe to structured text
                text_content = self._dataframe_to_text(df, sheet_name)
                
                if text_content.strip():
                    doc = Document(
                        page_content=text_content,
                        metadata={
                            "source": file_path.name,
                            "sheet": sheet_name,
                            "file_type": "excel",
                            "rows": len(df),
                            "columns": len(df.columns)
                        }
                    )
                    documents.append(doc)
            
            print(f"✓ Loaded {len(documents)} sheets from {file_path.name}")
            
        except Exception as e:
            print(f"✗ Error loading Excel {file_path.name}: {str(e)}")
            
        return documents
    
    def _dataframe_to_text(self, df: pd.DataFrame, sheet_name: str) -> str:
        """
        Convert a pandas DataFrame to a structured text representation.
        
        This format is optimized for financial data retrieval, making it easy
        for the LLM to understand the structure and extract values.
        
        Args:
            df: Pandas DataFrame
            sheet_name: Name of the sheet
            
        Returns:
            Formatted text representation
        """
        lines = [f"Sheet: {sheet_name}", "=" * 80, ""]
        
        # Add column headers
        lines.append("Columns: " + ", ".join(str(col) for col in df.columns))
        lines.append("")
        
        # Add each row with clear formatting
        for idx, row in df.iterrows():
            row_lines = []
            for col in df.columns:
                value = row[col]
                if pd.notna(value):  # Skip NaN values
                    row_lines.append(f"  {col}: {value}")
            
            if row_lines:
                lines.append(f"Record {idx + 1}:")
                lines.extend(row_lines)
                lines.append("")
        
        return "\n".join(lines)
    
    def load_all_documents(self) -> List[Document]:
        """
        Load all supported financial documents from the data directory.
        
        Returns:
            List of all loaded Document objects
        """
        all_documents = []
        
        print(f"\n📁 Loading documents from: {self.data_directory}")
        print("=" * 80)
        
        # Iterate through all files in directory
        for file_path in self.data_directory.iterdir():
            if not file_path.is_file():
                continue
                
            # Load based on file extension
            if file_path.suffix.lower() == '.pdf':
                documents = self.load_pdf(file_path)
                all_documents.extend(documents)
                
            elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                documents = self.load_excel(file_path)
                all_documents.extend(documents)
                
            else:
                print(f"⊘ Skipping unsupported file: {file_path.name}")
        
        print("=" * 80)
        print(f"📊 Total documents loaded: {len(all_documents)}\n")
        
        return all_documents


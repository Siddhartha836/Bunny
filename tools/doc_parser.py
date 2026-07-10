import os
import sys

def parse_pdf(file_path: str) -> str:
    """Extracts text contents from a PDF file using pypdf."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
        return text.strip()
    except Exception as e:
        return f"Failed to parse PDF: {str(e)}"

def parse_docx(file_path: str) -> str:
    """Extracts text contents from a Word Document (.docx or .doc) using win32com."""
    try:
        import win32com.client
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        
        doc_path = os.path.abspath(file_path)
        doc = word.Documents.Open(doc_path)
        
        text = doc.Content.Text
        doc.Close()
        word.Quit()
        return text.strip()
    except Exception as e:
        return f"Failed to parse Word file (COM): {str(e)}"

def parse_xlsx(file_path: str) -> str:
    """Extracts sheet data from an Excel Sheet (.xlsx or .xls) using win32com."""
    try:
        import win32com.client
        excel = win32com.client.Dispatch("Excel.Application")
        excel.Visible = False
        
        book_path = os.path.abspath(file_path)
        workbook = excel.Workbooks.Open(book_path)
        
        sheets_data = []
        for sheet in workbook.Sheets:
            sheets_data.append(f"--- Sheet: {sheet.Name} ---")
            used_range = sheet.UsedRange
            rows = used_range.Rows.Count
            cols = used_range.Columns.Count
            
            for r in range(1, rows + 1):
                row_vals = []
                for c in range(1, cols + 1):
                    val = used_range.Cells(r, c).Value
                    row_vals.append(str(val) if val is not None else "")
                if any(row_vals):
                    sheets_data.append(", ".join(row_vals))
                    
        workbook.Close(False)
        excel.Quit()
        return "\n".join(sheets_data).strip()
    except Exception as e:
        return f"Failed to parse Excel file (COM): {str(e)}"

def parse_pptx(file_path: str) -> str:
    """Extracts text contents from PowerPoint Presentation slides (.pptx or .ppt) using win32com."""
    try:
        import win32com.client
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        
        ppt_path = os.path.abspath(file_path)
        # 1 = True (ReadOnly), 2 = False (Untitled), 0 = False (WithWindow)
        presentation = powerpoint.Presentations.Open(ppt_path, 1, 0, 0)
        
        slides_data = []
        for idx, slide in enumerate(presentation.Slides):
            slides_data.append(f"--- Slide {idx+1} ---")
            for shape in slide.Shapes:
                if shape.HasTextFrame and shape.TextFrame.HasText:
                    slides_data.append(shape.TextFrame.TextRange.Text)
                    
        presentation.Close()
        powerpoint.Quit()
        return "\n".join(slides_data).strip()
    except Exception as e:
        return f"Failed to parse PowerPoint file (COM): {str(e)}"

def read_document_contents(file_path: str) -> str:
    """Unified file reader that parses PDF, Docx, Xlsx, Pptx or fallback text files."""
    path_abs = os.path.abspath(file_path)
    if not os.path.exists(path_abs):
        return f"Error: Document '{file_path}' does not exist."
        
    _, ext = os.path.splitext(path_abs.lower())
    
    if ext == ".pdf":
        return parse_pdf(path_abs)
    elif ext in [".docx", ".doc"]:
        return parse_docx(path_abs)
    elif ext in [".xlsx", ".xls"]:
        return parse_xlsx(path_abs)
    elif ext in [".pptx", ".ppt"]:
        return parse_pptx(path_abs)
    else:
        # Fallback to general text file read
        try:
            with open(path_abs, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            return f"Failed to read file contents: {str(e)}"

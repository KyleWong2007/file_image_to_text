import os
import fitz  # pymupdf
from docx import Document
import openpyxl
from openpyxl.drawing.image import Image as OpenpyxlImage
from sqlalchemy.orm import Session
from database import SessionLocal, FileRecord, FileStatus
from dify_client import DifyClient


class FileProcessor:
    def __init__(self):
        # 从环境变量获取 DIFY_API_KEY
        dify_api_key = os.getenv("DIFY_API_KEY", "")
        if not dify_api_key:
            raise ValueError("DIFY_API_KEY environment variable is required")
        self.dify_client = DifyClient(api_key=dify_api_key)

    def process(self, file_path: str, output_path: str):
        ext = os.path.splitext(file_path)[1].lower()
        content = ""
        if ext == ".pdf":
            content = self.process_pdf(file_path)
        elif ext in [".docx", ".doc"]:
            content = self.process_docx(file_path)
        elif ext == ".xlsx":
            content = self.process_xlsx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    def process_pdf(self, file_path: str):
        print(f"Processing PDF: {file_path}")
        doc = fitz.open(file_path)
        full_text = []
        
        for page_num, page in enumerate(doc):
            print(f"Processing page {page_num}")
            blocks = page.get_text("dict")["blocks"]
            blocks.sort(key=lambda b: b["bbox"][1])
            
            page_has_content = False
            
            for block in blocks:
                if block["type"] == 0:  # Text
                    text = ""
                    for line in block["lines"]:
                        for span in line["spans"]:
                            text += span["text"]
                        text += "\n"
                    if text.strip():
                        full_text.append(text)
                        page_has_content = True
                        print(f"Page {page_num}: Found text ({len(text)} chars)")
                elif block["type"] == 1:  # Image
                    page_has_content = True
                    print(f"Page {page_num}: Found image")
                    image_bytes = block["image"]
                    temp_img_path = f"temp_img_{page_num}_{block['number']}.png"
                    with open(temp_img_path, "wb") as f:
                        f.write(image_bytes)
                    
                    try:
                        desc = self.get_image_description(temp_img_path)
                        print(f"Page {page_num}: Image description: {desc}")
                        full_text.append(f"\n[Image Description: {desc}]\n")
                    except Exception as e:
                        print(f"Page {page_num}: Image processing failed: {e}")
                        full_text.append(f"\n[Image Processing Failed: {str(e)}]\n")
                    finally:
                        if os.path.exists(temp_img_path):
                            os.remove(temp_img_path)
            
            if not page_has_content:
                print(f"Page {page_num}: No content detected, trying fallback")
                try:
                    pix = page.get_pixmap()
                    temp_page_path = f"temp_page_{page_num}.png"
                    pix.save(temp_page_path)
                    
                    desc = self.get_image_description(temp_page_path)
                    print(f"Page {page_num}: Fallback description: {desc}")
                    full_text.append(f"\n[Page {page_num+1} Description: {desc}]\n")
                    
                    if os.path.exists(temp_page_path):
                        os.remove(temp_page_path)
                except Exception as e:
                    print(f"Error processing scanned page {page_num}: {e}")

        return "\n".join(full_text)

    def process_docx(self, file_path: str):
        print(f"Processing DOCX: {file_path}")
        doc = Document(file_path)
        full_text = []
        
        print(f"Document has {len(doc.paragraphs)} paragraphs and {len(doc.tables)} tables")
        
        # Process Paragraphs
        for i, para in enumerate(doc.paragraphs):
            text = para.text
            full_text.append(text)
            if text.strip():
                print(f"Para {i}: Found text: {text[:20]}...")
            
            self._extract_images_from_runs(para.runs, full_text, i, doc)

        # Process Tables
        for t_idx, table in enumerate(doc.tables):
            print(f"Processing Table {t_idx}")
            for r_idx, row in enumerate(table.rows):
                row_text = []
                for c_idx, cell in enumerate(row.cells):
                    cell_text = cell.text
                    row_text.append(cell_text)
                    
                    # Also check for images in cell paragraphs
                    for p_idx, para in enumerate(cell.paragraphs):
                        self._extract_images_from_runs(para.runs, full_text, f"T{t_idx}R{r_idx}C{c_idx}P{p_idx}", doc)
                
                full_text.append(" | ".join(row_text))
                print(f"Table {t_idx} Row {r_idx}: {' | '.join(row_text)[:50]}...")

        print(f"Final full_text has {len(full_text)} segments")
        final_content = "\n".join(full_text)
        print(f"Final content length: {len(final_content)}")
        return final_content

    def process_xlsx(self, file_path: str):
        print(f"Processing XLSX: {file_path}")
        wb = openpyxl.load_workbook(file_path, data_only=True)
        full_text = []

        for sheet_name in wb.sheetnames:
            print(f"Processing Sheet: {sheet_name}")
            ws = wb[sheet_name]
            full_text.append(f"\n--- Sheet: {sheet_name} ---\n")

            # Extract Text
            for row in ws.iter_rows(values_only=True):
                # Filter out None values and convert to string
                row_text = [str(cell) if cell is not None else "" for cell in row]
                # Join with tabs or pipes
                line = " | ".join(row_text).strip()
                if line.replace("|", "").strip(): # Check if line has content
                    full_text.append(line)
            
            # Extract Images
            # openpyxl stores images in ws._images (internal) or ws.images (newer versions, but sometimes unreliable)
            # Let's try accessing _images which is commonly used for this
            if hasattr(ws, '_images'):
                for i, image in enumerate(ws._images):
                    print(f"Found image {i} in sheet {sheet_name}")
                    try:
                        # image.ref contains the cell reference (e.g. 'A1') if available, but sometimes it's just a marker
                        # image.data is the bytes
                        # or image.path if it's a link
                        
                        # In openpyxl, 'image' is usually an instance of openpyxl.drawing.image.Image
                        # It might wrap a PIL image or just have the data
                        
                        image_data = None
                        if hasattr(image, 'ref'): # It might be an anchor
                             pass 

                        # Try to get image bytes. 
                        # If it was loaded from a file, it might have .fp or .ref
                        # But simpler way is to save it if it has a ref to a PIL image
                        
                        temp_img_path = f"temp_xlsx_img_{sheet_name}_{i}.png"
                        
                        # Check if it has a PIL image
                        if image.ref and hasattr(image, 'pilImage') and image.pilImage:
                             image.pilImage.save(temp_img_path)
                             image_data = True
                        # Or if we can access the bytes directly (some versions)
                        elif hasattr(image, '_data'):
                             with open(temp_img_path, "wb") as f:
                                 f.write(image._data())
                             image_data = True
                        else:
                            # Fallback: try to save using the image object itself if it has a save method (unlikely for openpyxl Image)
                            # Actually openpyxl Image object is a wrapper around PIL Image usually
                            try:
                                # If it's a PIL image wrapper
                                image.image.save(temp_img_path)
                                image_data = True
                            except:
                                print(f"Could not extract image data for image {i}")

                        if image_data:
                            desc = self.get_image_description(temp_img_path)
                            print(f"Sheet {sheet_name} Image {i}: {desc}")
                            full_text.append(f"\n[Image Description: {desc}]\n")
                            
                            if os.path.exists(temp_img_path):
                                os.remove(temp_img_path)
                                
                    except Exception as e:
                        print(f"Error extracting xlsx image {i} in {sheet_name}: {e}")

        return "\n".join(full_text)

    def _extract_images_from_runs(self, runs, full_text, location_id, doc):
        for run in runs:
            if 'w:drawing' in run._element.xml:
                xml = run._element.xml
                if 'r:embed="' in xml:
                    print(f"Location {location_id}: Found image")
                    try:
                        start = xml.find('r:embed="') + 9
                        end = xml.find('"', start)
                        r_id = xml[start:end]
                        
                        if r_id in doc.part.related_parts:
                            image_part = doc.part.related_parts[r_id]
                            image_bytes = image_part.blob
                            
                            content_type = image_part.content_type
                            ext = ".png"
                            if "jpeg" in content_type: ext = ".jpg"
                            
                            temp_img_path = f"temp_docx_img_{r_id}{ext}"
                            with open(temp_img_path, "wb") as f:
                                f.write(image_bytes)
                                
                            desc = self.get_image_description(temp_img_path)
                            print(f"Location {location_id}: Image description: {desc}")
                            full_text.append(f"\n[Image Description: {desc}]\n")
                            
                            if os.path.exists(temp_img_path):
                                os.remove(temp_img_path)
                    except Exception as e:
                        print(f"Error extracting docx image at {location_id}: {e}")
                        full_text.append("\n[Image detected but failed to extract]\n")

    def get_image_description(self, image_path: str):
        print(f"Getting description for {image_path}")
        upload_resp = self.dify_client.upload_file(image_path)
        if not upload_resp or 'id' not in upload_resp:
            print(f"Upload failed: {upload_resp}")
            return "Failed to upload image to Dify"
        
        file_id = upload_resp['id']
        print(f"Uploaded file ID: {file_id}")
        
        inputs = {
            "img": {
                "transfer_method": "local_file",
                "upload_file_id": file_id,
                "type": "image"
            }
        }
        resp = self.dify_client.run_workflow(inputs, file_id=None)
        print(f"Workflow response: {resp}")
        
        if resp and 'data' in resp and 'outputs' in resp['data']:
            outputs = resp['data']['outputs']
            if isinstance(outputs, dict):
                return outputs.get('text', str(outputs))
            return str(outputs)
            
        return "No description returned"

def process_file_task(file_id: int, file_path: str):
    print(f"Starting task for file {file_id}")
    db = SessionLocal()
    try:
        file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
        if not file_record:
            print("File record not found")
            return
        
        file_record.status = FileStatus.PROCESSING
        db.commit()
        
        processor = FileProcessor()
        result_filename = f"{file_id}.txt"
        result_path = os.path.join("results", result_filename)
        
        processor.process(file_path, result_path)
        print(f"Processing complete. Result saved to {result_path}")
            
        file_record.status = FileStatus.COMPLETED
        file_record.result_path = result_path
        db.commit()
        
        # Clean up original file if needed, or keep it. 
        # Usually good to keep for a bit or until explicit cleanup.
        
    except Exception as e:
        print(f"Task failed: {e}")
        file_record.status = FileStatus.FAILED
        file_record.error_message = str(e)
        db.commit()
    finally:
        db.close()

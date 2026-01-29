import requests
import os

class DifyClient:
    def __init__(self, api_key: str, base_url: str = None):
        # 如果没有传入base_url，则尝试从环境变量获取，否则使用默认值
        if base_url is None:
            base_url = os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")
        
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}"
        }

    def upload_file(self, file_path: str, user: str = "doc2txt-user"):
        url = f"{self.base_url}/files/upload"
        try:
            # Determine mime type based on extension
            ext = os.path.splitext(file_path)[1].lower()
            mime_type = "application/octet-stream"
            if ext in [".jpg", ".jpeg"]:
                mime_type = "image/jpeg"
            elif ext == ".png":
                mime_type = "image/png"
            elif ext == ".webp":
                mime_type = "image/webp"
                
            with open(file_path, "rb") as f:
                files = {
                    "file": (os.path.basename(file_path), f, mime_type)
                }
                data = {
                    "user": user
                }
                response = requests.post(url, headers=self.headers, files=files, data=data)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            print(f"Error uploading file to Dify: {e}")
            # If upload fails, we might want to retry or raise
            raise e

    def run_workflow(self, inputs: dict, file_id: str = None, user: str = "doc2txt-user"):
        url = f"{self.base_url}/workflows/run"
        
        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": user
        }
        
        if file_id:
            payload["files"] = [
                {
                    "type": "image",
                    "transfer_method": "local_file",
                    "upload_file_id": file_id
                }
            ]
            
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error running workflow: {e}")
            raise e

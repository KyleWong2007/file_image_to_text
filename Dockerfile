FROM python:3.9-slim

WORKDIR /app

# Install system dependencies for pymupdf/fitz if needed (usually wheels are fine)
# RUN apt-get update && apt-get install -y ...

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ensure start.sh is executable
RUN chmod +x start.sh

EXPOSE 8000

# Note: Make sure to pass DIFY_API_KEY environment variable when running the container
CMD ["./start.sh"]

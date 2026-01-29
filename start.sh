#!/bin/bash

echo "Starting File to Text Converter..."

if [ -z "$DIFY_API_KEY" ]; then
  echo "Error: DIFY_API_KEY environment variable is not set!"
  echo "Please set it before running this script or copy .env.example to .env and update the values."
  exit 1
fi

echo "Using DIFY_API_KEY with ${#DIFY_API_KEY} characters"
uvicorn main:app --host 0.0.0.0 --port 8000

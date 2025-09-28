#!/usr/bin/env python3
"""
n8n Integration Example for Text File Cleaner
This file shows how to integrate the text file cleaner with n8n workflows.
"""

import json
import sys
from pathlib import Path
from text_file_cleaner import clean_text_files_n8n

def main():
    """
    Main function for n8n integration.
    Reads input from stdin and outputs results to stdout.
    """
    try:
        # Read input from n8n (JSON format)
        input_data = json.loads(sys.stdin.read())
        
        # Extract parameters
        directory = input_data.get('directory', '')
        max_line_length = input_data.get('max_line_length', 80)
        encoding = input_data.get('encoding', 'utf-8')
        method = input_data.get('method', 'async')
        max_workers = input_data.get('max_workers', 10)
        
        # Validate required parameters
        if not directory:
            result = {"error": "Directory parameter is required"}
        else:
            # Process files
            result = clean_text_files_n8n(
                directory=directory,
                max_line_length=max_line_length,
                encoding=encoding,
                method=method,
                max_workers=max_workers
            )
        
        # Output result for n8n
        print(json.dumps(result, indent=2))
        
    except Exception as e:
        error_result = {
            "error": f"Processing failed: {str(e)}",
            "type": type(e).__name__
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Simple test script to verify the text file cleaner works correctly.
"""

import tempfile
from pathlib import Path
from text_file_cleaner_simple import TextFileCleaner, clean_text_files_n8n

def create_test_file(file_path: Path):
    """Create a test file with various issues."""
    content = """This is a normal line
This line has a tab\tand carriage return\r
This line has non-printable chars\x00\x01\x02
This line is too long and should be truncated because it exceeds the maximum line length limit
Short line
Another line with mixed issues\t\r\x00
"""
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

def test_cleaner():
    """Test the text file cleaner functionality."""
    print("Testing text file cleaner...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create test file
        test_file = temp_path / "test.txt"
        create_test_file(test_file)
        
        print(f"Created test file: {test_file}")
        print("Original content:")
        with open(test_file, 'r', encoding='utf-8') as f:
            print(repr(f.read()))
        
        # Test the cleaner
        cleaner = TextFileCleaner(max_line_length=50)
        stats = cleaner.clean_file_sync(test_file)
        
        print(f"\nCleaning results:")
        print(f"  Files processed: {stats.files_processed}")
        print(f"  Lines cleaned: {stats.lines_cleaned}")
        print(f"  Characters removed: {stats.characters_removed}")
        print(f"  Processing time: {stats.processing_time:.4f}s")
        
        print("\nCleaned content:")
        with open(test_file, 'r', encoding='utf-8') as f:
            print(repr(f.read()))
        
        # Test n8n function
        print("\nTesting n8n function...")
        result = clean_text_files_n8n(str(temp_path), max_line_length=50)
        print(f"n8n function result: {result}")

if __name__ == "__main__":
    test_cleaner()
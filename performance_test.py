#!/usr/bin/env python3
"""
Performance test script for the text file cleaner.
Creates test files and measures processing performance.
"""

import asyncio
import tempfile
import time
from pathlib import Path
from text_file_cleaner import TextFileCleaner, find_text_files
import random
import string

def create_test_files(directory: Path, num_files: int = 100, lines_per_file: int = 1000):
    """
    Create test files with various types of content for performance testing.
    
    Args:
        directory: Directory to create test files in
        num_files: Number of files to create
        lines_per_file: Number of lines per file
    """
    print(f"Creating {num_files} test files with {lines_per_file} lines each...")
    
    # Create directory if it doesn't exist
    directory.mkdir(parents=True, exist_ok=True)
    
    for i in range(num_files):
        file_path = directory / f"test_file_{i:04d}.txt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            for j in range(lines_per_file):
                # Create lines with various issues
                line_length = random.randint(20, 120)  # Random length
                
                # Add some non-printable characters
                content = ''.join(random.choices(string.printable, k=line_length))
                
                # Add some control characters
                if random.random() < 0.1:  # 10% chance
                    content = content[:10] + '\t\r' + content[12:]
                
                # Add some non-printable characters
                if random.random() < 0.05:  # 5% chance
                    content = content[:20] + '\x00\x01\x02' + content[23:]
                
                f.write(content + '\n')
    
    print(f"Created test files in {directory}")

async def test_performance():
    """Test the performance of different processing methods."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create test files
        create_test_files(temp_path, num_files=50, lines_per_file=500)
        
        # Find created files
        text_files = find_text_files(temp_path)
        print(f"Found {len(text_files)} files for testing")
        
        # Test async method
        print("\nTesting async method...")
        cleaner = TextFileCleaner(max_line_length=80)
        start_time = time.time()
        stats_async = await cleaner.clean_files_async(text_files, max_workers=10)
        async_time = time.time() - start_time
        
        print(f"Async method results:")
        print(f"  Files processed: {stats_async.files_processed}")
        print(f"  Lines cleaned: {stats_async.lines_cleaned}")
        print(f"  Characters removed: {stats_async.characters_removed}")
        print(f"  Time: {async_time:.2f}s")
        print(f"  Files/second: {stats_async.files_processed/async_time:.2f}")
        
        # Recreate test files for multiprocess test
        create_test_files(temp_path, num_files=50, lines_per_file=500)
        text_files = find_text_files(temp_path)
        
        # Test multiprocess method
        print("\nTesting multiprocess method...")
        start_time = time.time()
        stats_multiprocess = cleaner.clean_files_multiprocess(text_files, max_workers=4)
        multiprocess_time = time.time() - start_time
        
        print(f"Multiprocess method results:")
        print(f"  Files processed: {stats_multiprocess.files_processed}")
        print(f"  Lines cleaned: {stats_multiprocess.lines_cleaned}")
        print(f"  Characters removed: {stats_multiprocess.characters_removed}")
        print(f"  Time: {multiprocess_time:.2f}s")
        print(f"  Files/second: {stats_multiprocess.files_processed/multiprocess_time:.2f}")
        
        # Performance comparison
        print(f"\nPerformance comparison:")
        print(f"  Async method: {async_time:.2f}s ({stats_async.files_processed/async_time:.2f} files/s)")
        print(f"  Multiprocess method: {multiprocess_time:.2f}s ({stats_multiprocess.files_processed/multiprocess_time:.2f} files/s)")
        
        if async_time < multiprocess_time:
            print(f"  Async method is {multiprocess_time/async_time:.2f}x faster")
        else:
            print(f"  Multiprocess method is {async_time/multiprocess_time:.2f}x faster")

if __name__ == "__main__":
    asyncio.run(test_performance())
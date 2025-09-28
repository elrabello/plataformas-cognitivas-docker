#!/usr/bin/env python3
"""
High-performance text file cleaner for n8n workflows.
Processes multiple text files in parallel, removing non-printable characters
and ensuring consistent line lengths.
"""

import os
import re
import asyncio
import aiofiles
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from typing import List, Tuple, Optional
import argparse
import time
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ProcessingStats:
    """Statistics for file processing."""
    files_processed: int = 0
    lines_cleaned: int = 0
    characters_removed: int = 0
    processing_time: float = 0.0
    errors: int = 0

class TextFileCleaner:
    """
    High-performance text file cleaner with multiple optimization strategies.
    """
    
    def __init__(self, max_line_length: int = 80, encoding: str = 'utf-8'):
        """
        Initialize the text file cleaner.
        
        Args:
            max_line_length: Maximum allowed line length
            encoding: File encoding to use
        """
        self.max_line_length = max_line_length
        self.encoding = encoding
        
        # Pre-compile regex patterns for better performance
        self.non_printable_pattern = re.compile(r'[^\x20-\x7E\n\r\t]')
        self.control_chars_pattern = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]')
        
        # Characters to remove (tab, lf, cr before end of line)
        self.unwanted_chars_pattern = re.compile(r'[\t\r]')
        
    def clean_line(self, line: str) -> str:
        """
        Clean a single line by removing non-printable characters and unwanted chars.
        
        Args:
            line: Input line to clean
            
        Returns:
            Cleaned line
        """
        # Remove non-printable characters except newline at the end
        if line.endswith('\n'):
            content = line[:-1]
            has_newline = True
        else:
            content = line
            has_newline = False
            
        # Remove control characters and unwanted chars
        content = self.control_chars_pattern.sub('', content)
        content = self.unwanted_chars_pattern.sub('', content)
        
        # Ensure line doesn't exceed max length
        if len(content) > self.max_line_length:
            content = content[:self.max_line_length]
            
        # Pad with spaces if too short
        if len(content) < self.max_line_length:
            content = content.ljust(self.max_line_length)
            
        return content + '\n' if has_newline else content
    
    async def clean_file_async(self, file_path: Path) -> ProcessingStats:
        """
        Clean a single file asynchronously.
        
        Args:
            file_path: Path to the file to clean
            
        Returns:
            Processing statistics
        """
        stats = ProcessingStats()
        start_time = time.time()
        
        try:
            # Read file asynchronously
            async with aiofiles.open(file_path, 'r', encoding=self.encoding) as file:
                lines = await file.readlines()
            
            # Clean lines
            cleaned_lines = []
            for line in lines:
                original_length = len(line)
                cleaned_line = self.clean_line(line)
                cleaned_lines.append(cleaned_line)
                
                # Update stats
                stats.lines_cleaned += 1
                stats.characters_removed += original_length - len(cleaned_line)
            
            # Write cleaned file asynchronously
            async with aiofiles.open(file_path, 'w', encoding=self.encoding) as file:
                await file.writelines(cleaned_lines)
            
            stats.files_processed = 1
            stats.processing_time = time.time() - start_time
            
            logger.info(f"Cleaned {file_path.name}: {stats.lines_cleaned} lines, "
                       f"{stats.characters_removed} chars removed in {stats.processing_time:.2f}s")
            
        except Exception as e:
            stats.errors = 1
            logger.error(f"Error processing {file_path}: {e}")
            
        return stats
    
    def clean_file_sync(self, file_path: Path) -> ProcessingStats:
        """
        Clean a single file synchronously (for multiprocessing).
        
        Args:
            file_path: Path to the file to clean
            
        Returns:
            Processing statistics
        """
        stats = ProcessingStats()
        start_time = time.time()
        
        try:
            # Read file
            with open(file_path, 'r', encoding=self.encoding) as file:
                lines = file.readlines()
            
            # Clean lines
            cleaned_lines = []
            for line in lines:
                original_length = len(line)
                cleaned_line = self.clean_line(line)
                cleaned_lines.append(cleaned_line)
                
                # Update stats
                stats.lines_cleaned += 1
                stats.characters_removed += original_length - len(cleaned_line)
            
            # Write cleaned file
            with open(file_path, 'w', encoding=self.encoding) as file:
                file.writelines(cleaned_lines)
            
            stats.files_processed = 1
            stats.processing_time = time.time() - start_time
            
            logger.info(f"Cleaned {file_path.name}: {stats.lines_cleaned} lines, "
                       f"{stats.characters_removed} chars removed in {stats.processing_time:.2f}s")
            
        except Exception as e:
            stats.errors = 1
            logger.error(f"Error processing {file_path}: {e}")
            
        return stats
    
    async def clean_files_async(self, file_paths: List[Path], max_workers: int = 10) -> ProcessingStats:
        """
        Clean multiple files asynchronously with controlled concurrency.
        
        Args:
            file_paths: List of file paths to clean
            max_workers: Maximum number of concurrent workers
            
        Returns:
            Combined processing statistics
        """
        total_stats = ProcessingStats()
        start_time = time.time()
        
        # Use semaphore to limit concurrent file operations
        semaphore = asyncio.Semaphore(max_workers)
        
        async def clean_with_semaphore(file_path):
            async with semaphore:
                return await self.clean_file_async(file_path)
        
        # Process files concurrently
        tasks = [clean_with_semaphore(file_path) for file_path in file_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Aggregate results
        for result in results:
            if isinstance(result, ProcessingStats):
                total_stats.files_processed += result.files_processed
                total_stats.lines_cleaned += result.lines_cleaned
                total_stats.characters_removed += result.characters_removed
                total_stats.errors += result.errors
        
        total_stats.processing_time = time.time() - start_time
        return total_stats
    
    def clean_files_multiprocess(self, file_paths: List[Path], max_workers: int = None) -> ProcessingStats:
        """
        Clean multiple files using multiprocessing for CPU-bound tasks.
        
        Args:
            file_paths: List of file paths to clean
            max_workers: Maximum number of worker processes
            
        Returns:
            Combined processing statistics
        """
        total_stats = ProcessingStats()
        start_time = time.time()
        
        if max_workers is None:
            max_workers = min(len(file_paths), os.cpu_count() or 1)
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_path = {
                executor.submit(self.clean_file_sync, file_path): file_path 
                for file_path in file_paths
            }
            
            # Collect results
            for future in future_to_path:
                try:
                    result = future.result()
                    total_stats.files_processed += result.files_processed
                    total_stats.lines_cleaned += result.lines_cleaned
                    total_stats.characters_removed += result.characters_removed
                    total_stats.errors += result.errors
                except Exception as e:
                    total_stats.errors += 1
                    logger.error(f"Error in multiprocessing: {e}")
        
        total_stats.processing_time = time.time() - start_time
        return total_stats

def find_text_files(directory: Path, extensions: List[str] = None) -> List[Path]:
    """
    Find all text files in a directory.
    
    Args:
        directory: Directory to search
        extensions: List of file extensions to include
        
    Returns:
        List of text file paths
    """
    if extensions is None:
        extensions = ['.txt', '.log', '.csv', '.tsv', '.dat']
    
    text_files = []
    for ext in extensions:
        text_files.extend(directory.glob(f'**/*{ext}'))
    
    return text_files

async def main():
    """Main function for command-line usage."""
    parser = argparse.ArgumentParser(description='High-performance text file cleaner')
    parser.add_argument('directory', help='Directory containing text files')
    parser.add_argument('--max-length', type=int, default=80, help='Maximum line length')
    parser.add_argument('--encoding', default='utf-8', help='File encoding')
    parser.add_argument('--method', choices=['async', 'multiprocess'], default='async',
                       help='Processing method')
    parser.add_argument('--max-workers', type=int, default=10, help='Maximum concurrent workers')
    parser.add_argument('--extensions', nargs='+', default=['.txt', '.log', '.csv'],
                       help='File extensions to process')
    
    args = parser.parse_args()
    
    directory = Path(args.directory)
    if not directory.exists():
        logger.error(f"Directory {directory} does not exist")
        return
    
    # Find text files
    text_files = find_text_files(directory, args.extensions)
    if not text_files:
        logger.warning(f"No text files found in {directory}")
        return
    
    logger.info(f"Found {len(text_files)} text files to process")
    
    # Initialize cleaner
    cleaner = TextFileCleaner(max_line_length=args.max_length, encoding=args.encoding)
    
    # Process files
    if args.method == 'async':
        stats = await cleaner.clean_files_async(text_files, args.max_workers)
    else:
        stats = cleaner.clean_files_multiprocess(text_files, args.max_workers)
    
    # Print results
    logger.info(f"Processing complete!")
    logger.info(f"Files processed: {stats.files_processed}")
    logger.info(f"Lines cleaned: {stats.lines_cleaned}")
    logger.info(f"Characters removed: {stats.characters_removed}")
    logger.info(f"Errors: {stats.errors}")
    logger.info(f"Total time: {stats.processing_time:.2f}s")
    logger.info(f"Files per second: {stats.files_processed/stats.processing_time:.2f}")

# n8n compatible functions
def clean_text_files_n8n(directory: str, max_line_length: int = 80, 
                        encoding: str = 'utf-8', method: str = 'async',
                        max_workers: int = 10) -> dict:
    """
    n8n compatible function for cleaning text files.
    
    Args:
        directory: Directory containing text files
        max_line_length: Maximum line length
        encoding: File encoding
        method: Processing method ('async' or 'multiprocess')
        max_workers: Maximum concurrent workers
        
    Returns:
        Dictionary with processing results
    """
    directory_path = Path(directory)
    if not directory_path.exists():
        return {"error": f"Directory {directory} does not exist"}
    
    # Find text files
    text_files = find_text_files(directory_path)
    if not text_files:
        return {"error": f"No text files found in {directory}"}
    
    # Initialize cleaner
    cleaner = TextFileCleaner(max_line_length=max_line_length, encoding=encoding)
    
    # Process files
    if method == 'async':
        stats = asyncio.run(cleaner.clean_files_async(text_files, max_workers))
    else:
        stats = cleaner.clean_files_multiprocess(text_files, max_workers)
    
    return {
        "files_processed": stats.files_processed,
        "lines_cleaned": stats.lines_cleaned,
        "characters_removed": stats.characters_removed,
        "errors": stats.errors,
        "processing_time": stats.processing_time,
        "files_per_second": stats.files_processed / stats.processing_time if stats.processing_time > 0 else 0
    }

if __name__ == "__main__":
    asyncio.run(main())
# High-Performance Text File Cleaner

A Python solution for cleaning large numbers of text files with optimal performance, designed for use in n8n workflows.

## Features

- **High Performance**: Uses async I/O and multiprocessing for maximum speed
- **Memory Efficient**: Processes files line by line to minimize memory usage
- **Flexible**: Supports multiple file formats and configurable line lengths
- **n8n Compatible**: Easy integration with n8n workflows
- **Robust Error Handling**: Continues processing even if individual files fail

## What It Does

1. **Reads text files** from a specified directory
2. **Validates line lengths** against a maximum limit
3. **Removes non-printable characters** (except newlines at line ends)
4. **Removes unwanted characters** like tabs, carriage returns before line ends
5. **Pads or truncates lines** to ensure consistent length
6. **Rewrites cleaned files** back to disk

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
python text_file_cleaner.py /path/to/text/files --max-length 80 --method async --max-workers 10
```

### Python Script

```python
from text_file_cleaner import clean_text_files_n8n

result = clean_text_files_n8n(
    directory="/path/to/text/files",
    max_line_length=80,
    encoding="utf-8",
    method="async",  # or "multiprocess"
    max_workers=10
)

print(f"Processed {result['files_processed']} files")
print(f"Cleaned {result['lines_cleaned']} lines")
print(f"Removed {result['characters_removed']} characters")
```

### n8n Integration

1. **Install the Python Function (Raw) node** in n8n
2. **Add the text_file_cleaner.py** to your n8n environment
3. **Use the n8n_integration_example.py** as a template

Example n8n workflow:
```json
{
  "nodes": [
    {
      "name": "Python Function",
      "type": "n8n-nodes-python-function",
      "parameters": {
        "code": "return clean_text_files_n8n($input.directory, $input.max_length)"
      }
    }
  ]
}
```

## Performance Optimization

### Async Method (Recommended for I/O bound tasks)
- Uses `aiofiles` for non-blocking file operations
- Processes multiple files concurrently
- Best for large files or many small files

### Multiprocess Method (Recommended for CPU bound tasks)
- Uses `ProcessPoolExecutor` for parallel processing
- Each file processed in separate process
- Best for files requiring heavy text processing

## Configuration Options

- `max_line_length`: Maximum allowed line length (default: 80)
- `encoding`: File encoding (default: 'utf-8')
- `method`: Processing method ('async' or 'multiprocess')
- `max_workers`: Maximum concurrent workers (default: 10)
- `extensions`: File extensions to process (default: ['.txt', '.log', '.csv'])

## Performance Testing

Run the performance test to compare methods:

```bash
python performance_test.py
```

This will create test files and measure processing speed for both async and multiprocess methods.

## Expected Performance

- **Small files (< 1MB)**: 100-500 files/second
- **Medium files (1-10MB)**: 50-200 files/second  
- **Large files (> 10MB)**: 10-50 files/second

Performance depends on:
- File size and number of lines
- System resources (CPU, memory, disk I/O)
- Number of characters to remove
- Processing method chosen

## Error Handling

The cleaner continues processing even if individual files fail:
- Logs errors for failed files
- Returns statistics including error count
- Preserves original files if cleaning fails

## Memory Usage

- Processes files line by line to minimize memory usage
- Uses generators where possible
- Configurable worker limits to control resource usage

## Supported File Types

- `.txt` - Plain text files
- `.log` - Log files
- `.csv` - Comma-separated values
- `.tsv` - Tab-separated values
- `.dat` - Data files
- Custom extensions via configuration
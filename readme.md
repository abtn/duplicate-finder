# Python Duplicate File Finder

A simple, efficient command-line tool to find duplicate files in a directory using SHA-256 hashing. It utilizes multiprocessing to speed up the scanning process on large directories.

## Features

- **Fast Scanning:** Uses Python's `multiprocessing` to utilize all CPU cores.
- **Safe Comparison:** Uses SHA-256 hashing to accurately identify identical files, regardless of filename.
- **Progress Tracking:** Automatically detects if `tqdm` is installed for a progress bar, or falls back to a simple counter.
- **Report Generation:** Saves a detailed list of duplicates to `duplicate_results.txt`.

## Requirements

- Python 3.6+
- (Optional) `tqdm` library for a nicer progress bar.

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/duplicate-finder.git
   ```
2. (Optional) Install tqdm:
   ```bash
   pip install tqdm
   ```

## Usage

Run the script:
```bash
python dup_finder.py
```

You will be prompted to enter a directory path. If left blank, it scans the current folder.

## How it Works

1. The script walks through the target directory recursively.
2. It splits the file list into batches and sends them to worker processes.
3. Each worker calculates the SHA-256 hash of the file.
4. The main process collects the hashes and groups identical ones together.
5. Results are printed to the console and saved to a text file.

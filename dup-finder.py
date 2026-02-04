import os
import hashlib
from collections import defaultdict
import time
import signal
import sys
from multiprocessing import Pool, cpu_count

# Optional: Check if user has 'tqdm' installed for a nice progress bar
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

class DuplicateFinder:
    def __init__(self):
        self.interrupted = False
        self.total_files = 0
        
    def signal_handler(self, signum, frame):
        """Handle interrupt signals for cancellation"""
        print("\n[!] Interrupt received. Stopping scan...")
        self.interrupted = True
        # We need to set the flag so the loop stops, 
        # but pool termination is handled by the context manager or main loop
        
    def get_file_hash(self, filepath):
        """Calculate SHA-256 hash with dynamic chunk sizing"""
        if self.interrupted:
            return None
            
        try:
            file_size = os.path.getsize(filepath)
            
            # Dynamic chunk sizing
            if file_size < 1024 * 1024:  # < 1MB
                chunk_size = 8192
            elif file_size < 100 * 1024 * 1024:  # < 100MB
                chunk_size = 65536
            else:  # Large files
                chunk_size = 1048576  # 1MB
            
            hasher = hashlib.sha256()
            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    hasher.update(chunk)
            
            return (filepath, hasher.hexdigest(), file_size)
        except (OSError, PermissionError) as e:
            # print(f"Skipping {filepath}: {e}") # Optional: verbose logging
            return None

    def find_duplicates(self, directory):
        """Find duplicates using multiprocessing with progress tracking"""
        signal.signal(signal.SIGINT, self.signal_handler)
        
        print(f"Scanning directory: {directory}")
        
        # 1. Collect all file paths
        file_list = []
        for root, _, files in os.walk(directory):
            for filename in files:
                filepath = os.path.join(root, filename)
                file_list.append(filepath)
        
        self.total_files = len(file_list)
        
        if self.total_files == 0:
            print("No files found.")
            return {}
            
        print(f"Found {self.total_files} files. Scanning...")
        
        # 2. Setup Multiprocessing
        # Use cpu_count but cap at 8 to prevent freezing on lower-end systems
        num_processes = min(cpu_count(), 8)
        
        start_time = time.time()
        results = []
        
        try:
            with Pool(processes=num_processes) as pool:
                # imap_unordered is faster and allows us to track progress
                # We use the 'get_file_hash' method as the worker function
                if HAS_TQDM:
                    # Use tqdm for a nice progress bar if available
                    results = list(tqdm(pool.imap_unordered(self.get_file_hash, file_list), 
                                      total=self.total_files, desc="Hashing"))
                else:
                    # Fallback to simple counter
                    for i, res in enumerate(pool.imap_unordered(self.get_file_hash, file_list)):
                        if self.interrupted: break
                        if (i + 1) % 100 == 0 or (i + 1) == self.total_files:
                            print(f"Progress: {i + 1}/{self.total_files} files processed", end='\r')
                        results.append(res)
                        
        except KeyboardInterrupt:
            print("\nScan cancelled by user.")
            return {}
            
        # 3. Process Results
        file_hashes = defaultdict(list)
        for res in results:
            if res:
                filepath, f_hash, f_size = res
                file_hashes[f_hash].append({'path': filepath, 'size': f_size})
        
        elapsed = time.time() - start_time
        print(f"\nScan completed in {elapsed:.2f} seconds.")
        
        return file_hashes

    def write_results(self, directory, duplicates):
        """Write results to result.txt"""
        result_path = os.path.join(directory, "duplicate_results.txt")
        
        try:
            with open(result_path, 'w', encoding='utf-8') as f:
                f.write("DUPLICATE FILE FINDER RESULTS\n")
                f.write("="*40 + "\n\n")
                
                # Filter for actual duplicates (count > 1)
                dup_groups = {k: v for k, v in duplicates.items() if len(v) > 1}
                
                if not dup_groups:
                    f.write("No duplicate files found.\n")
                else:
                    f.write(f"Found {len(dup_groups)} duplicate groups.\n\n")
                    
                    # Sort by total size of the group (largest duplicates first)
                    # or just sort by the size of the files in the group
                    sorted_hashes = sorted(
                        dup_groups.items(), 
                        key=lambda item: item[1][0]['size'], 
                        reverse=True
                    )
                    
                    for h_val, files in sorted_hashes:
                        f.write(f"Size: {files[0]['size']} bytes | Hash: {h_val[:16]}...\n")
                        for i, file_info in enumerate(files, 1):
                            f.write(f"  {i}. {file_info['path']}\n")
                        f.write("-" * 40 + "\n")
            
            print(f"Results saved to: {result_path}")
            
        except Exception as e:
            print(f"Error writing results: {e}")

def main():
    # Input handling
    target_dir = input("Enter directory to scan (leave blank for current): ").strip()
    if not target_dir:
        target_dir = os.getcwd()
    
    if not os.path.exists(target_dir):
        print("Error: Directory does not exist.")
        return

    finder = DuplicateFinder()
    
    # Find duplicates
    hashes = finder.find_duplicates(target_dir)
    
    # Display Summary
    actual_dups = {k: v for k, v in hashes.items() if len(v) > 1}
    if actual_dups:
        print(f"\n[!] Found {len(actual_dups)} sets of duplicate files.")
        finder.write_results(target_dir, actual_dups)
    else:
        print("\n[+] No duplicate files found.")

if __name__ == "__main__":
    # multiprocessing protection
    main()
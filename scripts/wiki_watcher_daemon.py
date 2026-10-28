#!/usr/bin/env python3
"""
wiki_watcher_daemon.py
Real-time Inotify/Watchdog Daemon for Sonagi LLM-Wiki.
Watches vault directories (including 10_Sources/Inbox) for markdown file events.
Incrementally updates the FAISS index with debounce and notifies the RAG server.
"""

import os
import sys
import time
import threading
import urllib.request
import json
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Add playgrounds scripts to python path
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS_DIR not in sys.path:
    sys.path.append(SCRIPTS_DIR)

from wiki_incremental_indexer import IncrementalIndexer

VAULT_ROOT = os.environ.get("VAULT_ROOT", "/home/ubuntu/llm-wiki")
WATCH_SUBDIRS = [
    "10_Sources",
    "01_Projects",
    "02_Areas",
    "03_Resources",
    "00_System"
]
RAG_RELOAD_URL = os.environ.get("SONAGI_RAG_RELOAD_URL", "http://127.0.0.1:13888/v0/reload-index")
DEBOUNCE_SECONDS = float(os.environ.get("WATCHER_DEBOUNCE", "1.0"))

class DebouncedBatchHandler(FileSystemEventHandler):
    def __init__(self, indexer: IncrementalIndexer, on_flush_callback=None):
        super().__init__()
        self.indexer = indexer
        self.on_flush_callback = on_flush_callback
        self.pending_adds = set()
        self.pending_deletes = set()
        self.lock = threading.Lock()
        self.timer = None

    def _is_target_file(self, path: str) -> bool:
        if not path.endswith(".md"):
            return False
        # Ignore temporary files, git folders, trash, caches
        ignored = [".git", ".trash", "uploads", "node_modules", ".smart-env", ".tmp", "~"]
        if any(ign in path for ign in ignored):
            return False
        return True

    def on_created(self, event):
        if event.is_directory or not self._is_target_file(event.src_path):
            return
        self._schedule_event(add_path=event.src_path)

    def on_modified(self, event):
        if event.is_directory or not self._is_target_file(event.src_path):
            return
        self._schedule_event(add_path=event.src_path)

    def on_deleted(self, event):
        if event.is_directory or not self._is_target_file(event.src_path):
            return
        self._schedule_event(del_path=event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        if self._is_target_file(event.src_path):
            self._schedule_event(del_path=event.src_path)
        if self._is_target_file(event.dest_path):
            self._schedule_event(add_path=event.dest_path)

    def _schedule_event(self, add_path: str = None, del_path: str = None):
        with self.lock:
            if del_path:
                self.pending_deletes.add(del_path)
                if del_path in self.pending_adds:
                    self.pending_adds.remove(del_path)
            if add_path:
                self.pending_adds.add(add_path)
                if add_path in self.pending_deletes:
                    self.pending_deletes.remove(add_path)

            if self.timer is not None:
                self.timer.cancel()
            self.timer = threading.Timer(DEBOUNCE_SECONDS, self._process_batch)
            self.timer.start()

    def _process_batch(self):
        with self.lock:
            adds = list(self.pending_adds)
            dels = list(self.pending_deletes)
            self.pending_adds.clear()
            self.pending_deletes.clear()
            self.timer = None

        if not adds and not dels:
            return

        print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] --- Processing Batch: {len(adds)} add/modify, {len(dels)} delete ---")
        
        # 1. Process deletes
        if dels:
            removed = self.indexer.remove_files(dels)
            print(f"  • Removed {removed} chunk(s) from {len(dels)} deleted file(s)")

        # 2. Process adds / updates
        if adds:
            indexed_files, added_chunks = self.indexer.index_files(adds)
            print(f"  • Indexed {indexed_files} file(s), +{added_chunks} chunk(s). Total vectors: {self.indexer.index.ntotal}")

        # 3. Notify RAG Server
        self._notify_rag_server()

        if self.on_flush_callback:
            try:
                self.on_flush_callback(adds, dels)
            except Exception as e:
                print(f"Callback error: {e}", file=sys.stderr)

    def _notify_rag_server(self):
        try:
            req = urllib.request.Request(
                RAG_RELOAD_URL,
                data=json.dumps({"source": "wiki_watcher_daemon", "total": self.indexer.index.ntotal}).encode('utf-8'),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                if data.get("status") == "ok":
                    print(f"  • RAG Server successfully reloaded index in memory! (Total: {data.get('total')})")
        except Exception as e:
            # RAG server might be restarting or not yet updated with reload endpoint
            print(f"  • Note: RAG reload notification skipped ({e})")

def start_daemon():
    print("=" * 60)
    print("🚀 Starting Sonagi FAISS Real-time Incremental Watcher Daemon")
    print(f"Vault Root: {VAULT_ROOT}")
    print(f"Debounce Window: {DEBOUNCE_SECONDS}s")
    print("=" * 60)

    indexer = IncrementalIndexer()
    print(f"Loaded existing FAISS Index: {indexer.index.ntotal} vectors, {len(indexer.metadata)} chunks.")

    event_handler = DebouncedBatchHandler(indexer)
    observer = Observer()

    watched_count = 0
    for sub in WATCH_SUBDIRS:
        target_dir = os.path.join(VAULT_ROOT, sub)
        if os.path.exists(target_dir):
            observer.schedule(event_handler, target_dir, recursive=True)
            print(f"  👁️  Watching: {target_dir} (recursive)")
            watched_count += 1
        else:
            print(f"  ⚠️  Directory not found (skipped): {target_dir}")

    if watched_count == 0:
        print("❌ Error: No valid directories to watch! Exiting.")
        sys.exit(1)

    observer.start()
    print("✅ Watcher daemon is active and listening for file system events...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Watcher Daemon...")
        observer.stop()
    observer.join()
    print("Watcher Daemon stopped cleanly.")

if __name__ == "__main__":
    start_daemon()

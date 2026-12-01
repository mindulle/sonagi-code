#!/usr/bin/env python3
"""
wiki_incremental_indexer.py
Zero-click high-speed incremental FAISS indexer for Sonagi LLM-Wiki.
Supports adding, updating, and removing single/multiple markdown files without rebuilding the entire index.
"""

import os
import sys
import hashlib
import pickle
import numpy as np
import faiss
import threading
from typing import List, Dict, Tuple, Optional
from sentence_transformers import SentenceTransformer

VAULT_ROOT = os.environ.get("VAULT_ROOT", "/home/ubuntu/llm-wiki")
INDEX_PATH = os.path.join(VAULT_ROOT, "00_System/_executables/wiki_index.faiss")
METADATA_PATH = os.path.join(VAULT_ROOT, "00_System/_executables/wiki_metadata.pkl")
MODEL_NAME = "all-MiniLM-L6-v2"

_global_lock = threading.Lock()
_model_instance = None

def get_embed_model():
    global _model_instance
    if _model_instance is None:
        _model_instance = SentenceTransformer(MODEL_NAME)
    return _model_instance

def chunk_markdown(content: str) -> List[str]:
    """Simple chunking by headers or paragraph limits."""
    chunks = []
    lines = content.split('\n')
    current_chunk = ""
    
    for line in lines:
        if line.startswith('#'):
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = line + "\n"
        else:
            current_chunk += line + "\n"
            if len(current_chunk) > 1000:
                chunks.append(current_chunk.strip())
                current_chunk = ""
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return [c for c in chunks if len(c) > 20]

def compute_file_hash(content: str) -> str:
    return hashlib.md5(content.encode('utf-8')).hexdigest()

def normalize_rel_path(path: str) -> str:
    abs_path = os.path.abspath(path)
    abs_vault = os.path.abspath(VAULT_ROOT)
    if abs_path.startswith(abs_vault):
        return os.path.relpath(abs_path, abs_vault)
    return path

class IncrementalIndexer:
    def __init__(self, index_path=INDEX_PATH, metadata_path=METADATA_PATH):
        self.index_path = index_path
        self.metadata_path = metadata_path
        self.lock = _global_lock
        self._load()

    def _load(self):
        with self.lock:
            if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
                self.index = faiss.read_index(self.index_path)
                with open(self.metadata_path, 'rb') as f:
                    self.metadata = pickle.load(f)
            else:
                embed_model = get_embed_model()
                dim = embed_model.get_sentence_embedding_dimension()
                self.index = faiss.IndexFlatL2(dim)
                self.metadata = []

            # Ensure every item has an 'id' attribute matching its positional index or unique id
            self._rebuild_id_map()

    def _rebuild_id_map(self):
        # We enforce 1-to-1 matching: item at index i has id=i
        # If mismatch, reassign id = idx
        for i, m in enumerate(self.metadata):
            m['id'] = i
        self.path_to_indices = {}
        for idx, m in enumerate(self.metadata):
            p = m.get('path', '')
            if p:
                if p not in self.path_to_indices:
                    self.path_to_indices[p] = []
                self.path_to_indices[p].append(idx)

    def _save_atomic(self):
        tmp_idx = self.index_path + ".tmp"
        tmp_meta = self.metadata_path + ".tmp"
        
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        faiss.write_index(self.index, tmp_idx)
        with open(tmp_meta, 'wb') as f:
            pickle.dump(self.metadata, f)
            
        os.replace(tmp_idx, self.index_path)
        os.replace(tmp_meta, self.metadata_path)

    def remove_files(self, file_paths: List[str]) -> int:
        """Removes all chunks corresponding to the given file paths from FAISS and metadata."""
        with self.lock:
            all_ids_to_remove = set()
            for p in file_paths:
                rel_path = normalize_rel_path(p)
                if rel_path in self.path_to_indices:
                    all_ids_to_remove.update(self.path_to_indices[rel_path])

            if not all_ids_to_remove:
                return 0

            remove_array = np.array(sorted(list(all_ids_to_remove)), dtype=np.int64)
            self.index.remove_ids(remove_array)

            # Filter metadata
            new_metadata = [m for m in self.metadata if m['id'] not in all_ids_to_remove]
            self.metadata = new_metadata
            self._rebuild_id_map()
            self._save_atomic()
            return len(remove_array)

    def index_files(self, file_paths: List[str]) -> Tuple[int, int]:
        """
        Incrementally index or re-index files.
        If file exists in index, old chunks are removed first, then new chunks are appended.
        Returns: (number_of_files_indexed, number_of_chunks_added)
        """
        model = get_embed_model()
        new_chunks = []
        new_chunk_meta = []
        files_to_remove_old = []

        for p in file_paths:
            full_path = os.path.join(VAULT_ROOT, p) if not os.path.isabs(p) else p
            if not os.path.exists(full_path):
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                print(f"[IncrementalIndexer] Error reading {full_path}: {e}", file=sys.stderr)
                continue

            rel_path = normalize_rel_path(full_path)
            chunks = chunk_markdown(content)
            if not chunks:
                continue

            file_hash = compute_file_hash(content)
            files_to_remove_old.append(rel_path)

            for i, chunk in enumerate(chunks):
                new_chunks.append(chunk)
                new_chunk_meta.append({
                    "path": rel_path,
                    "chunk_idx": i,
                    "content": chunk,
                    "hash": file_hash,
                    "mtime": os.path.getmtime(full_path)
                })

        if not new_chunks:
            return (0, 0)

        # Generate embeddings
        embeddings = model.encode(new_chunks, batch_size=32, convert_to_numpy=True, show_progress_bar=False)

        with self.lock:
            # 1. Remove old vectors if existing
            all_ids_to_remove = set()
            for rel_p in files_to_remove_old:
                if rel_p in self.path_to_indices:
                    all_ids_to_remove.update(self.path_to_indices[rel_p])

            if all_ids_to_remove:
                remove_array = np.array(sorted(list(all_ids_to_remove)), dtype=np.int64)
                self.index.remove_ids(remove_array)
                self.metadata = [m for m in self.metadata if m['id'] not in all_ids_to_remove]
                # Re-align IDs before adding new vectors
                for idx, m in enumerate(self.metadata):
                    m['id'] = idx

            # 2. Add new vectors
            start_id = len(self.metadata)
            for idx, meta_item in enumerate(new_chunk_meta):
                meta_item['id'] = start_id + idx
                self.metadata.append(meta_item)

            self.index.add(embeddings.astype('float32'))
            self._rebuild_id_map()
            self._save_atomic()

        return (len(files_to_remove_old), len(new_chunks))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python wiki_incremental_indexer.py <file1.md> [file2.md ...]")
        sys.exit(1)
    
    files = sys.argv[1:]
    indexer = IncrementalIndexer()
    files_indexed, chunks_added = indexer.index_files(files)
    print(f"✅ Successfully indexed {files_indexed} file(s) with {chunks_added} chunk(s).")
    print(f"Total FAISS index size: {indexer.index.ntotal} vectors.")

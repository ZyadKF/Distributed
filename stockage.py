#!/usr/bin/env python3
"""
TP Stockage et Cache LRU - ENSTA 2026
Comparaison performances : RAM (Memcached) vs Système Fichiers + Cache LRU
"""

import os
import time
from PIL import Image
import io
from pymemcache.client import base

# ============================================================================
# CLASSE SYSTÈME DE FICHIERS
# ============================================================================

class FS:
    """Gestionnaire système de fichiers avec métriques de performance"""
    
    def __init__(self, base_dir="storage"):
        # # Crée répertoire de stockage si inexistant
        self.base_dir = base_dir
        if not os.path.exists(base_dir):
            os.makedirs(base_dir)
    
    def list(self):
        """Liste le contenu du répertoire"""
        return os.listdir(self.base_dir)
    
    def create(self, filename, data):
        """Écrit des données dans un fichier (retourne temps d'écriture)"""
        filepath = os.path.join(self.base_dir, filename)
        start_time = time.time()
        with open(filepath, "wb") as f:
            f.write(data)
        # # Mesure temps précis en microsecondes
        write_time = time.time() - start_time
        return write_time
    
    def read(self, filename):
        """Lit les données d'un fichier (retourne données + temps de lecture)"""
        filepath = os.path.join(self.base_dir, filename)
        start_time = time.time()
        with open(filepath, "rb") as f:
            data = f.read()
        read_time = time.time() - start_time
        return data, read_time
    
    def delete(self, filename):
        """Supprime un fichier"""
        filepath = os.path.join(self.base_dir, filename)
        if os.path.exists(filepath):
            os.remove(filepath)

# ============================================================================
# CLASSE MEMCACHED
# ============================================================================

class Mem:
    """Client Memcached avec métriques de performance"""
    
    def __init__(self, host='localhost', port=11211):
        self.client = base.Client((host, port))
    
    def create(self, key, data):
        """Stocke des données avec une clé (retourne temps d'écriture)"""
        start_time = time.time()
        self.client.set(key, data)
        write_time = time.time() - start_time
        return write_time
    
    def read(self, key):
        """Lit des données depuis une clé (retourne données + temps de lecture)"""
        start_time = time.time()
        data = self.client.get(key)
        read_time = time.time() - start_time
        return data, read_time
    
    def delete(self, key):
        """Supprime une clé"""
        self.client.delete(key)

# ============================================================================
# CACHE LRU (LISTE DOUBLEMENT CHAÎNÉE)
# ============================================================================

class Node:
    """Nœud d'une liste doublement chaînée (LRU)"""
    def __init__(self, key):
        self.key = key
        self.prev = None
        self.next = None

class LRU:
    """
    Cache LRU (Least Recently Used) avec éviction automatique
    - max_size : capacité maximale du cache
    - evict_count : nombre de clés à supprimer lors de saturation
    """
    
    def __init__(self, max_size=10, evict_count=1):
        self.max_size = max_size
        self.evict_count = evict_count
        self.cache = {}  # key -> Node
        self.head = None  # MRU (tête)
        self.tail = None  # LRU (queue)
    
    def _move_to_head(self, node):
        """# Déplace un nœud en tête (MRU)"""
        if node == self.head:
            return
        
        # Détacher le nœud
        if node.prev:
            node.prev.next = node.next
        if node.next:
            node.next.prev = node.prev
        if node == self.tail:
            self.tail = node.prev
        
        # Placer en tête (MRU)
        node.prev = None
        node.next = self.head
        if self.head:
            self.head.prev = node
        self.head = node
        if not self.tail:
            self.tail = node
    
    def _remove_node(self, node):
        """# Supprime un nœud de la liste"""
        if node.prev:
            node.prev.next = node.next
        if node.next:
            node.next.prev = node.prev
        if node == self.head:
            self.head = node.next
        if node == self.tail:
            self.tail = node.prev
    
    def create(self, key):
        """
        Ajoute une clé en MRU, éviction si saturation
        Retourne : liste des clés supprimées
        """
        evicted_keys = []
        
        if key in self.cache:
            # Déjà présent → déplacer en MRU
            self._move_to_head(self.cache[key])
        else:
            # Nouveau → ajouter en MRU
            new_node = Node(key)
            self.cache[key] = new_node
            new_node.next = self.head
            if self.head:
                self.head.prev = new_node
            self.head = new_node
            if not self.tail:
                self.tail = new_node
            
            # # ÉVCTION LRU si dépassement
            if len(self.cache) > self.max_size:
                for _ in range(self.evict_count):
                    if self.tail:
                        evicted_key = self.tail.key
                        evicted_keys.append(evicted_key)
                        del self.cache[evicted_key]
                        self.tail = self.tail.prev
                        if self.tail:
                            self.tail.next = None
                        else:
                            self.head = None
        
        return evicted_keys
    
    def read(self, key):
        """# Marque une clé comme récemment utilisée (MRU)"""
        if key in self.cache:
            self._move_to_head(self.cache[key])
    
    def delete(self, key):
        """# Supprime une clé du cache"""
        if key in self.cache:
            node = self.cache[key]
            self._remove_node(node)
            del self.cache[key]

# ============================================================================
# MEMCACHED + LRU INTÉGRÉ
# ============================================================================

class MemWithLRU:
    """Memcached avec gestion cache LRU intégrée"""
    
    def __init__(self, host='localhost', port=11211, max_cache_size=5, evict_count=1):
        self.client = base.Client((host, port))
        self.lru = LRU(max_cache_size, evict_count)
    
    def create(self, key, data):
        """# Stocke avec gestion LRU (supprime les LRU évincés)"""
        # Décider quelles clés supprimer (LRU)
        evicted_keys = self.lru.create(key)
        for k in evicted_keys:
            self.client.delete(k)
        
        # Mesurer performance write
        start_time = time.time()
        self.client.set(key, data)
        write_time = time.time() - start_time
        return write_time, evicted_keys
    
    def read(self, key):
        """# Lit avec mise à jour LRU (MRU)"""
        self.lru.read(key)
        start_time = time.time()
        data = self.client.get(key)
        read_time = time.time() - start_time
        return data, read_time
    
    def delete(self, key):
        """# Supprime avec mise à jour LRU"""
        self.lru.delete(key)
        self.client.delete(key)

# ============================================================================
# PRINCIPAL - TESTS COMPLÈTES
# ============================================================================

def main():
    """# Exécution complète du TP avec tous les tests"""
    
    # # 1. CHARGEMENT IMAGE TEST
    print("🚀 TP Stockage & Cache LRU - ENSTA 2026")
    print("=" * 50)
    
    # # Vérification image
    if not os.path.exists("image.png"):
        print("❌ image.png manquante !")
        return
    
    with open("image.png", "rb") as f:
        image_data = f.read()
    print(f"📸 Image chargée: {len(image_data)} bytes")
    
    # ============================================================================
    # TEST 1 : SYSTÈME DE FICHIERS
    # ============================================================================
    
    print("\n# ========== TEST 1 : SYSTÈME DE FICHIERS ==========")
    fs = FS()
    print(f"📁 Répertoire: {fs.base_dir}")
    print(f"📄 Fichiers: {fs.list()}")
    
    # Write
    write_time = fs.create("test.png", image_data)
    print(f"💾 FS Write time: {write_time:.6f}s")
    
    # Read + validation
    data, read_time = fs.read("test.png")
    print(f"📖 FS Read time: {read_time:.6f}s")
    print(f"🔍 Taille lue: {len(data)} bytes")
    
    # # VALIDATION NON-CORRUPTION
    image = Image.open(io.BytesIO(data))
    image.show()
    print("✅ Image FS validée (non corrompue)")
    
    # ============================================================================
    # TEST 2 : MEMCACHED + LRU
    # ============================================================================
    
    print("\n# ========== TEST 2 : MEMCACHED + LRU ==========")
    mem = MemWithLRU(max_cache_size=5, evict_count=1)
    
    # Test simple
    write_time, evicted = mem.create("img1", image_data)
    print(f"💾 Mem Write time: {write_time:.6f}s, Evicted: {evicted}")
    data, read_time = mem.read("img1")
    print(f"📖 Mem Read time: {read_time:.6f}s")
    
    # ============================================================================
    # TEST 3 : SATURATION LRU
    # ============================================================================
    
    print("\n# ========== TEST 3 : SATURATION LRU ==========")
    print("🧪 max_cache_size=5, on stocke 7 images...")
    
    for i in range(7):
        write_time, evicted = mem.create(f"img{i+1}", image_data)
        status = "🟢" if not evicted else "🔴"
        print(f"{status} img{i+1}: Write={write_time:.6f}s, Evicted={evicted}")
    
    # # VÉRIFICATION MRU / LRU
    print("\n# ========== VÉRIFICATION LRU ==========")
    data_mru, read_time_mru = mem.read("img7")  # Dernier = MRU
    data_lru = mem.client.get("img1")           # Premier = LRU évincé ?
    
    print(f"✅ img7 (MRU) Read: {read_time_mru:.6f}s")
    print(f"❌ img1 (LRU) {'évincé ✓' if data_lru is None else 'présent ?'}")
    
    # # VALIDATION FINALE
    print("\n# ========== VALIDATION FINALE ==========")
    image_final = Image.open(io.BytesIO(data_mru))
    image_final.show()
    print("🎉 TOUT LE TP EST TERMINÉ !")
    print("✅ FS, Memcached, LRU, validation non-corruption OK")

if __name__ == "__main__":
    main()

# TP Stockage & Cache LRU - ENSTA 2026

## Installation

```bash
# 1. Installer Memcached
sudo apt update
sudo apt install memcached
sudo systemctl start memcached
sudo systemctl enable memcached

# 2. Environnement virtuel
python3 -m venv venv
source venv/bin/activate

# 3. Dépendances
pip install pillow pymemcache

# 4. Image test
wget -O image.png https://www.python.org/static/img/python-logo.png
```

## Lancement

```bash
source venv/bin/activate
python stockage.py
```

## Objectifs du TP

**Objectif 1** : Comparer performances RAM vs système fichiers
- Mesurer temps d'écriture/lecture
- Valider non-corruption (affichage images)

**Objectif 2** : Implémenter cache LRU
- Liste doublement chaînée
- Éviction automatique des Least Recently Used
- Intégration Memcached + LRU

## Résultats attendus

```
FS Write : ~0.0002s
FS Read  : ~0.00006s
Mem Write: ~0.006s
Mem Read : ~0.001s
LRU Eviction: img1,img2 supprimés
Images affichées = non-corrupt
```

## Classes implémentées

- `FS` : Système fichiers
- `Mem` : Client Memcached  
- `LRU` : Cache LRU (liste chaînée)
- `MemWithLRU` : Memcached + LRU
# Atelier 1 · Ingestion

Le serveur local simule Bank Al-Maghrib, le HCP et la Banque mondiale. La [provenance des données](serveur/PROVENANCE.md) distingue les fichiers réels des données reconstituées. Le jeu de cours inclut les incidents de décembre de l’atelier 2.

Après [installation](../README.md), ouvrir deux terminaux à la racine du dépôt sous Ubuntu ou WSL.

### Terminal serveur

```bash
source .venv/bin/activate
cd atelier1
python serveur/serveur.py
```

### Terminal client

La clé ci-dessous est celle du simulateur local fourni pour le TP.

```bash
source .venv/bin/activate
cd atelier1
export BAM_API_KEY=atelier-inpt-2026
python ingest.py --from 2026-11-02 --to 2026-12-01
python rapport.py
cd ..
```

Sur une base neuve, cette période produit 24 lots chargés et 8 lots vides. Le rapport lit toutes les dates présentes. Les résultats évoluent donc après le chargement de décembre.

Pour poursuivre, garder le terminal client et sa variable d’environnement. Suivre la [suite du parcours](../README.md#reproduire-les-deux-ateliers).

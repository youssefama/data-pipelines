# Data Pipelines

**Observatoire macroéconomique du Maroc** · Youssef Amazzal · Master Data & AI, INPT

Les ateliers partagent un entrepôt DuckDB. Le premier collecte les observations et leurs versions. Le deuxième ouvre cet entrepôt en lecture seule et publie les données contrôlées dans une base distincte.

| Étape | Exécution | Livrables |
|---|---|---|
| 1. Ingestion | [Guide de l’atelier 1](atelier1/README.md) | [Compte rendu PDF](docs/atelier1/Compte_rendu_Atelier1_Youssef_Amazzal.pdf) · [Word](docs/atelier1/Compte_rendu_Atelier1_Youssef_Amazzal.docx) |
| 2. Préparation et qualité | [Guide de l’atelier 2](atelier2/README.md) | [Réponses](atelier2/REPONSES.md) · [Rapport](atelier2/rapport.txt) · [Test de fraîcheur](atelier2/captures/fraicheur.png) |

## Installation sous Ubuntu ou WSL

Depuis la racine, avec Python 3.11 ou plus récent et le module venv disponible, créer un environnement commun.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Reproduire les deux ateliers

Sur un clone neuf, suivre le [guide d’ingestion](atelier1/README.md) jusqu’au 1er décembre inclus. Garder le serveur actif. Dans le terminal client, depuis la racine avec l’environnement activé, exécuter ensuite les commandes suivantes.

```bash
cd atelier2
python chaine.py --from 2026-12-02 --to 2026-12-11
```

`chaine.py` lance l’ingestion depuis `../atelier1`, puis la préparation et le rapport. Les cours de décembre incluent déjà les [incidents pédagogiques](atelier2/PROVENANCE.md). Avec les corrections signées et la règle supplémentaire désactivée, le résultat attendu est de 32 lots publiés et 1 647 observations propres.

Conserver les dossiers côte à côte. Les bases locales `atelier1/var/warehouse.duckdb` et `atelier2/var/clean.duckdb`, les environnements et les secrets sont exclus de Git.

## Tester uniquement la fraîcheur par devise

Depuis la racine, après installation, ce test utilise deux bases en mémoire et ne nécessite aucun serveur.

```bash
cd atelier2
python test_fraicheur.py
```

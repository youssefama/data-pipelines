# Atelier 2 · Préparation et qualité des données

Youssef Amazzal · Master Data & AI · INPT

[Réponses aux sept questions](REPONSES.md) · [Rapport après reconstruction](rapport.txt) · [Capture du test](captures/fraicheur.png)

## Exécution

Depuis `atelier2`, utiliser Python 3.11 ou plus récent avec DuckDB et pandas. Sous PowerShell, l’environnement de l’atelier 1 peut être activé avec `..\atelier1\.venv\Scripts\Activate.ps1`. Pour un environnement neuf, utiliser `python -m pip install duckdb pandas`.

Le traitement principal lit `../atelier1/var/warehouse.duckdb` en lecture seule. Le rapport fourni suppose les lots de novembre et de décembre jusqu’au 11 inclus, avec les incidents décrits dans [PROVENANCE.md](PROVENANCE.md).

- `python profile.py` examine le brut. Le fichier local porte un « e » final.
- `python prepare.py` traite les lots non publiés. `python rapport_qualite.py` affiche le bilan.
- `python prepare.py --rebuild` efface et reconstruit les tables dérivées. Pour comparer deux configurations, utiliser deux copies de travail avec des bases de sortie distinctes dans `prepare.toml`. Changer la configuration seule ne rejoue pas les lots publiés.

**Bilan vérifié.** Les 32 lots publiés donnent 1 650 candidates et 1 647 observations après dédoublonnage. Il reste cinq avertissements, aucune ligne en quarantaine et trois corrections. Le fichier `rapport.txt` est une copie exacte du rapport initial. Il conserve la signature historique `amazzal` et l’empreinte `57fb26c6226a`. La signature complète dans le CSV donne désormais `7cba865f0578`. Cette empreinte couvre les CSV et `rules.toml`, pas les paramètres de publication.

## Pour aller plus loin

```powershell
python test_fraicheur.py
```

Le test appelle `prepare_batch` sur des lots synthétiques dans deux bases en mémoire. Aucun serveur ni entrepôt existant n’est nécessaire. Il active temporairement la règle, vérifie les décisions par assertions et compare le même lot avec la règle désactivée.

Dans `prepare.toml`, passer `enabled` à `true` sous `[publication.currency_freshness]` pour activer le contrôle bloquant sur BAM. Il est désactivé par défaut. La fenêtre comprend le jour logique du lot s’il est ouvré. Les jours fériés reprennent la fiche BAM de l’atelier 1 et doivent être actualisés avec elle.

L’audit cherche chaque ISO distinct de `currencies.csv` dans les indicateurs normalisés. Il combine les cours publiés disponibles à la date du lot et les lignes acceptées du seul lot courant. Il exclut les anciennes lignes du lot remplacé, les autres lots en attente et les observations futures. La date indiquée est celle du dernier cours publié, pas l’horodatage technique.

Une devise est exigée dès son entrée configurée dans `active_from`, ou dès le début si aucune date n’est précisée. XOF devient obligatoire le 3 décembre 2026. Dans le brut réel, son unique cours couvre les 3, 4 et 7. La simulation isolée avec extension retient donc les lots du 8 au 11 décembre, soit 28 publications sur 32.

**Lecture de la capture.** Dans le test, USD est retiré les 3, 4 et 7 décembre. Le lundi 7, les trois jours ouvrés sont le jeudi 3, le vendredi 4 et le lundi 7. Le cours du 2 ne suffit plus. Les 17 lignes restent en attente. Sans extension, ce même lot passe. Le test couvre aussi EURO/EUR, le jour férié du 6 novembre, un cours nul, un rejeu historique et la disparition de XOF.

![Sortie du test d’intégration en mémoire](captures/fraicheur.png)

## Sept patterns du cours

Les modules cités se trouvent dans `pipeline/`, sauf les scripts à la racine.

| Pattern | Statut | Réalisation et limite |
|---|---|---|
| Brut intact, propre recalculable | Implémenté | `store.connect` attache le brut en lecture seule. `drop_derived` supprime toutes les tables locales, ce qui suppose une base dédiée. |
| Profiler avant de nettoyer | Implémenté | `profile.py` examine volumes, types, unités, codes, variations et révisions. L’exécution est manuelle. |
| Règles déclaratives avec sévérité | Implémenté | `rules.evaluate` exécute les dix règles SQL de `rules.toml`. Les contrôles de lot ont leur propre logique Python. |
| Standardisation par référentiels | Implémenté | `standardize`, `match_series` et `unit_scale` alignent pays, séries, EURO et cotations pour 100 JPY. Une unité de forme inconnue reste inchangée. |
| Dédoublonnage par clé métier | Implémenté | `dedup.rebuild_clean` classe par priorité, version puis heure de chargement pour chaque indicateur, pays et période. Une égalité complète reste indéterminée. |
| Quarantaine plutôt que suppression | Implémenté | `quarantine.isolate` conserve un motif bloquant par ligne. `apply_corrections` journalise les corrections. Un rejeu remplace les traces du lot. |
| Écrire, auditer, publier | Implémenté | `runner.prepare_batch` enchaîne `write_staging`, `audit` et `publish`. La publication est transactionnelle, l’enregistrement du bilan est séparé. |

## Six familles de qualité

| Famille | Statut | Contrôles et limites |
|---|---|---|
| Complétude | Partiellement implémentée | `valeur_presente` bloque les valeurs nulles. L’unité n’est pas obligatoire. |
| Validité | Implémentée | `taux_positif`, `periode_lisible` et les trois contrôles de référentiel bloquent les lignes invalides. Une devise connue n’atteste pas la justesse du cours. |
| Unicité | Implémentée | `cle_unique_dans_lot` bloque les répétitions série, période, version. Les alias concurrents sont départagés ensuite par clé métier. |
| Cohérence | Partiellement implémentée | `periode_passee` avertit si la période dépasse la date logique. La stagnation sur 30 jours n’est pas implémentée. |
| Plage | Implémentée | `inflation_plausible` et `variation_journaliere` avertissent hors de [−5 %, 50 %] et au-delà de 5 % de variation. Sans valeur antérieure, aucune variation n’est calculée. |
| Fraîcheur et volume | Implémentée | `publish.audit` contrôle l’âge par source, les rejets et le volume entre 50 et 150 % de la médiane publiée. Sans historique, pas de comparaison de volume. `currency_problems` complète l’âge global sur option. |

Le seuil de rejet par source proposé en réponse 3 n’est pas implémenté. Le seuil effectif reste global à 10 %. Aucun audit ne s’exécute si aucun lot n’arrive.

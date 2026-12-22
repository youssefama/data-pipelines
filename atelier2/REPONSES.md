# Atelier 2 · Préparation et qualité

Youssef Amazzal

## 1. Le pipeline ouvre l'entrepôt de l'atelier 1 en lecture seule. Que se passerait-il si l'étape 7 écrivait les corrections directement dans brut.observations ? Que perdrait-on le jour où l'atelier 1 recharge un lot ?

Le mode READ_ONLY de DuckDB refuse cette écriture. Si on levait la protection, on perdrait la preuve de ce que BAM a envoyé, notamment les trois zéros du 4 décembre. Au prochain rechargement, l’atelier 1 remplacerait les lignes du lot et nos corrections manuelles disparaîtraient. Avec `corrections.csv`, on peut repartir des zéros, appliquer les mêmes corrections et retrouver l’ancienne valeur, le motif et l’auteur dans `corrections_applied`.

## 2. La règle de variation compare un cours à la dernière valeur publiée. Pourquoi pas à la dernière valeur reçue ? Que se passe-t-il le lendemain d'un lot retenu ?

La dernière valeur reçue peut être fausse ou appartenir à un lot retenu. Par exemple, prendre un cours nul comme référence rendrait la variation suivante inexploitable. Dans `dedup.add_previous`, la jointure ASOF cherche dans `clean_observations` la période strictement antérieure la plus proche pour le même indicateur et le même pays. Après un lot retenu, on compare donc au dernier cours effectivement publié. L’écart peut couvrir plusieurs jours, même si la règle s’appelle `variation_journaliere`.

## 3. Le seuil de publication est de 10 % pour toutes les sources. Pour le lot de l'Excel du HCP (593 lignes), est-ce trop strict ou trop laxiste ? Proposez une configuration par source dans prepare.toml.

Pour le classeur HCP, je trouve 10 % trop laxiste. Avec 593 lignes, 59 rejets passent encore et le lot est retenu à partir de 60. Une rubrique importante peut manquer bien avant ce seuil. Je proposerais les limites suivantes, à ajuster après plusieurs publications.

```toml
[publication.max_reject_rate_by_source]
bam = 0.10
hcp_cpi = 0.01
hcp_note = 0.05
worldbank = 0.02
```

À 1 %, le sixième rejet bloquerait le classeur. Cette configuration est une proposition. Aujourd’hui, `publish.audit` lit un seuil global. Il faudrait lui faire rechercher la source dans cette section et garder 10 % par défaut. Même un seuil bas ne garantit pas la présence de l’indice national.

## 4. La règle de survie fait passer l'Excel du HCP avant la note PDF. Dans quel cas faudrait-il l'inverse ? Comment le décider sans modifier le code ?

Je donnerais priorité à la note si elle publiait un rectificatif officiel plus récent pour le même mois et le même indice. Dans `reference/series.csv`, une priorité plus petite gagne. On peut passer `NOTE_DIV_ENSEMBLE` à 1 et `CPI_TOTAL` à 2, puis recalculer les lots concernés. Ce choix s’appliquerait à tous les mois en concurrence. Dans nos données, les deux doublons de l’indice national sont entre les tableaux par division et par ville des PDF, pas entre Excel et PDF.

## 5. Le seuil de fraîcheur de l'Excel du HCP est de 365 jours, et son lot a 246 jours de retard. Que se passerait-il avec 92 jours, comme pour la note ? Le lot serait-il retenu à raison, et que deviendrait l'indice national ?

Avec 92 jours, les 246 jours mesurés dépassent le seuil et le lot entier reste en attente. Ce serait une fausse alerte pour ce classeur, dont la diffusion est irrégulière. Sur une reconstruction à vide, l’indice national perdrait décembre 2025 à mars 2026. Les notes ne couvrent pas ces quatre mois. Lors d’un rejeu sur une base déjà alimentée, le refus laisse en place les données publiées précédemment.

## 6. Le pipeline ne détecte pas qu'une valeur est restée identique trente jours de suite (une source figée). Quelle famille de règle ? Quelle sévérité ?

Je classerais ce contrôle dans la cohérence temporelle. Les fichiers peuvent arriver à l’heure avec une valeur toujours identique. Pour chaque indicateur et pays, je vérifierais que les 30 dates de cotation attendues sont présentes et que le minimum égale le maximum après standardisation. Je commencerais par un avertissement, car un cours arrondi ou administré peut rester stable. Les dates absentes relèvent de la fraîcheur. Ce contrôle de stagnation n’est pas implémenté.

## 7. Comparez la quarantaine de l'atelier 1 (un lot entier refusé à l'entrée) et celle de l'atelier 2 (des lignes isolées après lecture). Pourquoi les deux sont-elles nécessaires ?

L’atelier 1 protège la lecture du lot. Un classeur tronqué, par exemple, est copié avec son manifeste et ses motifs en quarantaine. L’atelier 2 contrôle le sens des observations après lecture. Les trois zéros du 4 décembre étaient numériques et le volume était normal. Ils ont pourtant été isolés, puis le taux de rejet de 3/17 a bloqué les 14 autres lignes avant correction. Les deux niveaux couvrent donc des erreurs différentes et permettent un rejeu ciblé.

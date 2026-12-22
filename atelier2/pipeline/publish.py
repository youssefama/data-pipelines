"""Étape 7 : écrire en zone d'attente, auditer le lot, ne publier qu'au-dessus du seuil."""
from datetime import timedelta

from pipeline.dedup import rebuild_clean
from pipeline.store import CONFIG

COLUMNS = "batch_id, source, series_id, indicator, country, period, value, unit, priority, version, loaded_at"


def write_staging(con, ok, batch_id):
    con.execute("DELETE FROM staging WHERE batch_id = ?", [batch_id])
    con.register("ok", ok)
    con.execute(f"INSERT INTO staging SELECT {COLUMNS} FROM ok")
    con.unregister("ok")

def business_window(day, config):
    """Jours de cotation attendus, du plus récent au plus ancien."""
    days = []
    if config["business_days"] < 1:
        raise ValueError("business_days doit être positif")
    while len(days) < config["business_days"]:
        if day.weekday() < 5 and day not in config["holidays"]:
            days.append(day)
        day -= timedelta(days=1)
    return days


def currency_problems(con, batch_id, refs, config):
    day = con.execute("SELECT run_date FROM brut.ingestion_batches WHERE batch_id = ?",
                      [batch_id]).fetchone()[0]
    window = business_window(day, config)
    # Au rejeu, la publication remplacera les anciennes lignes du même lot.
    # Un lot arrivé après la date logique ne peut pas couvrir un manque passé.
    quotes = con.execute("""
        SELECT c.indicator, c.period, true AS published
        FROM clean_observations c JOIN brut.ingestion_batches b USING (batch_id)
        WHERE c.source = ? AND c.batch_id <> ? AND b.run_date <= ?
          AND c.period <= b.run_date AND c.value > 0 AND isfinite(c.value)
        UNION ALL
        SELECT indicator, period, false FROM staging
        WHERE source = ? AND batch_id = ? AND period <= ? AND value > 0 AND isfinite(value)
    """, [config["source"], batch_id, day, config["source"], batch_id, day]).fetchall()
    last, covered = {}, set()
    for indicator, period, published in quotes:
        if period.weekday() >= 5 or period in config["holidays"]:
            continue
        if published:
            last[indicator] = max(period, last.get(indicator, period))
        if period in window:
            covered.add(indicator)

    problems = []
    for iso in sorted(set(refs["currencies"].values())):
        if day < config.get("active_from", {}).get(iso, day):
            continue
        key = f"FX_{iso}"
        if key not in covered:
            problems.append(f"{iso} : aucun cours sur {len(window)} jours ouvrés "
                            f"({window[-1]} au {window[0]}), "
                            f"dernier cours publié : {last.get(key, 'aucun')}")
    return problems


def audit(con, source, rows_in, rows_quarantined, age_days, *, batch_id=None, refs=None):
    """Les contrôles du lot entier : part de lignes en quarantaine, volume, fraîcheur."""
    rules = CONFIG["publication"]
    problems = []
    rate = rows_quarantined / rows_in if rows_in else 0.0
    if rate > rules["max_reject_rate"]:
        problems.append(f"{rate:.0%} des lignes en quarantaine, le seuil est {rules['max_reject_rate']:.0%}")
    usual = con.execute("SELECT median(rows_in) FROM prep_batches WHERE source = ? AND status = 'publié'",
                        [source]).fetchall()[0][0]
    if usual and rows_in < rules["min_volume_ratio"] * usual:
        problems.append(f"volume trop faible : {rows_in} lignes, {usual:.0f} d'habitude")
    if usual and rows_in > rules["max_volume_ratio"] * usual:
        problems.append(f"volume trop élevé : {rows_in} lignes, {usual:.0f} d'habitude")
    max_age = rules["max_age_days"].get(source)
    if max_age is not None and age_days > max_age:
        problems.append(f"lot périmé : données vieilles de {age_days} jours, {max_age} au plus")
    fx = rules.get("currency_freshness", {})
    if fx.get("enabled") and source == fx["source"]:
        problems.extend(currency_problems(con, batch_id, refs, fx))
    return rate, problems

def publish(con, batch_id):
    """Tout ou rien : les candidates du lot remplacent les anciennes, puis la table propre est recalculée."""
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute("DELETE FROM candidates WHERE batch_id = ?", [batch_id])
        con.execute("INSERT INTO candidates SELECT * FROM staging WHERE batch_id = ?", [batch_id])
        con.execute("DELETE FROM staging WHERE batch_id = ?", [batch_id])
        rebuild_clean(con)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

def register(con, r):
    con.execute("INSERT OR REPLACE INTO prep_batches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp, ?)",
                [r["batch_id"], r["source"], r["rows_in"], r["rows_ok"], r["rows_quarantined"], r["warnings"],
                 r["reject_rate"], r["status"], r["rules_sha"], r["message"]])

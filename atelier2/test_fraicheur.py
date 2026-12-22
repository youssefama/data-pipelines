"""Tests d'intégration sur deux bases DuckDB en mémoire, sans serveur."""
from datetime import date
from unittest.mock import patch

import duckdb

from pipeline.publish import business_window
from pipeline.rules import load_rules
from pipeline.runner import prepare_batch
from pipeline.standardize import load_references
from pipeline.store import CONFIG, SCHEMA


def test_fraicheur():
    refs, rules = load_references(), load_rules()
    fx = CONFIG["publication"]["currency_freshness"]
    codes = sorted(set(refs["currencies"].values()))
    assert refs["currencies"]["EURO"] == "EUR"
    assert business_window(date(2026, 11, 9), fx) == [
        date(2026, 11, d) for d in (9, 5, 4)]
    print("Calendrier BAM : 09/11, 05/11, 04/11 (week-end et 06/11 férié exclus)")
    print(f"Référentiel : {len(refs['currencies'])} alias, {len(codes)} devises ISO")
    with duckdb.connect(":memory:") as con, patch.dict(fx, enabled=True):
        con.execute(SCHEMA)
        con.execute("ATTACH ':memory:' AS brut")
        con.execute("CREATE TABLE brut.ingestion_batches(batch_id VARCHAR, run_date DATE)")
        con.execute("""CREATE TABLE brut.observations(
            _batch_id VARCHAR, _source VARCHAR, series_id VARCHAR, period DATE,
            value DOUBLE, unit VARCHAR, version INTEGER, _loaded_at TIMESTAMP, _ingest_date DATE)""")

        def lot(day, missing=None, zero=None):
            dt = date(2026, 12, day)
            batch = f"bam-{dt:%Y%m%d}"
            con.execute("INSERT INTO brut.ingestion_batches VALUES (?, ?)", [batch, dt])
            for code in codes:
                if code == missing or (code == "XOF" and day < 3):
                    continue
                alias = "EURO" if code == "EUR" else code
                con.execute("INSERT INTO brut.observations VALUES (?, 'bam', ?, ?, ?, ?, 1, ?, ?)",
                            [batch, f"FX_{alias}_MAD", dt, 0 if code == zero else 1,
                             f"MAD pour 1 {alias}", dt, dt])
            # Les échéances gardent le volume à 17 lignes, même avec un cours absent.
            for year in range(2027, 2036):
                con.execute("INSERT INTO brut.observations VALUES (?, 'bam', ?, ?, 3, '%', 1, ?, ?)",
                            [batch, f"BDT_{year}-01-01", dt, dt, dt])
            return replay(batch)

        def replay(batch):
            r = prepare_batch(con, batch, "bam", refs, rules)
            print(f"{batch}   {r['rows_in']:2} lignes   {r['rows_quarantined']} en quarantaine   {r['status']}")
            if r["message"]:
                print(r["message"])
            return r

        print("\nLot complet (EURO = EUR), puis retrait de USD jeudi, vendredi et lundi")
        assert lot(2)["status"] == "publié"
        assert con.execute("SELECT count(*) FROM clean_observations WHERE indicator='FX_EUR'").fetchone()[0] == 1
        for day in (3, 4):
            assert lot(day, "USD")["status"] == "publié"
        r = lot(7, "USD")
        assert r["status"] == "retenu" and r["message"].startswith("USD") and "2026-12-02" in r["message"]
        assert con.execute("SELECT count(*) FROM clean_observations WHERE batch_id='bam-20261207'").fetchone()[0] == 0
        print("Lignes en attente :", con.execute("SELECT count(*) FROM staging").fetchone()[0])

        print("\nUSD nul le 8 : la quarantaine ne satisfait pas la règle")
        r = lot(8, zero="USD")
        assert r["rows_quarantined"] == 1 and r["message"].startswith("USD")
        print("\nContrôle sans extension : même lot du 7")
        with patch.dict(fx, enabled=False):
            assert replay("bam-20261207")["status"] == "publié"
        print("\nRejeu avec extension après publication ultérieure")
        assert lot(9)["status"] == "publié"
        assert replay("bam-20261207")["status"] == "retenu"
        print("\nXOF absent depuis le 9 décembre")
        for day in (10, 11, 14):
            r = lot(day, "XOF")
        assert r["status"] == "retenu" and r["message"].startswith("XOF")
        print("Tous les contrôles sont validés.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Exécuter sans -O pour conserver les assertions.")
    test_fraicheur()


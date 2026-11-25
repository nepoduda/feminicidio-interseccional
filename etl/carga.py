import os
import pandas as pd
from sqlalchemy import create_engine, text

uri = os.environ["AIVEN_PG_URI"].replace("postgres://", "postgresql+psycopg2://", 1)
engine = create_engine(uri)

df = pd.read_csv("dados.tratados/fato_violencia.csv", sep=";", encoding="utf-8-sig")

with engine.begin() as con:
    con.execute(text("""
        CREATE TABLE IF NOT EXISTS fato_violencia (
            fonte TEXT NOT NULL,
            tipo_ocorrencia TEXT NOT NULL,
            uf CHAR(2) NOT NULL,
            ano SMALLINT NOT NULL,
            mes SMALLINT NOT NULL,
            raca_cor TEXT NOT NULL,
            qtd INTEGER NOT NULL,
            PRIMARY KEY (fonte, tipo_ocorrencia, uf, ano, mes, raca_cor)
        )
    """))
    con.execute(text("DELETE FROM fato_violencia"))

df.to_sql("fato_violencia", engine, if_exists="append", index=False, chunksize=500)

with engine.connect() as con:
    print("Linhas no banco:", con.execute(text("SELECT COUNT(*) FROM fato_violencia")).scalar())
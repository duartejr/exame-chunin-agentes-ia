"""Prepara os dados publicados (dados/) para rodar nesta maquina.

Copia dados/ para mlruns-data/ trocando o marcador @@RAIZ@@ pelo caminho deste clone
(o MLflow grava caminhos absolutos no banco e nos artefatos). Idempotente: se mlruns-data/
ja existe, nao faz nada. Para refazer, apague mlruns-data/.
"""

import shutil
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ORIGEM, DESTINO, TOKEN = RAIZ / "dados", RAIZ / "mlruns-data", "@@RAIZ@@"


def main():
    if DESTINO.exists():
        print("mlruns-data/ ja existe; nada a fazer.")
        return
    shutil.copytree(ORIGEM, DESTINO)
    c = sqlite3.connect(DESTINO / "mlflow.db")
    for (t,) in c.execute("select name from sqlite_master where type='table'").fetchall():
        for col in c.execute(f'pragma table_info("{t}")').fetchall():
            if col[2].upper().startswith(("VARCHAR", "TEXT", "CLOB", "STRING", "")):
                try:
                    c.execute(f'update "{t}" set "{col[1]}"=replace("{col[1]}",?,?) where "{col[1]}" like ?',
                              (TOKEN, str(RAIZ), f"%{TOKEN}%"))
                except sqlite3.Error:
                    pass
    c.commit(); c.execute("vacuum"); c.close()
    for f in (DESTINO / "artifacts").rglob("*"):
        if f.is_file():
            try:
                s = f.read_text()
            except (UnicodeDecodeError, OSError):
                continue
            if TOKEN in s:
                f.write_text(s.replace(TOKEN, str(RAIZ)))
    print("mlruns-data/ pronto em", DESTINO)


if __name__ == "__main__":
    main()

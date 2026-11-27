from calendar import isleap
import os
from pathlib import Path
import zipfile
import cdsapi

# ============================================================
# CONFIGURAÇÕES (AJUSTE AQUI PARA OUTRA CIDADE DO MA)
# ============================================================
# Para baixar dados de outra cidade do Maranhão:
# 1. Altere CIDADE_NOME (ex.: "Grajaú", "Imperatriz", "Bacabal")
# 2. Altere AREA_CIDADE no formato [Norte, Oeste, Sul, Leste]
#    (lembrando que latitudes ao sul e longitudes a oeste são negativas)
CIDADE_NOME = "Sucupira"
AREA_CIDADE = [-6.30, -44.40, -6.65, -44.00]  # [N, W, S, E] - Sucupira (MA)

# Caminho relativo padrão (ou definido via variável de ambiente ERA5_OUTDIR)
OUTDIR = Path(os.getenv("ERA5_OUTDIR", "dados/era5_cidades_ma")) / CIDADE_NOME
OUTDIR.mkdir(parents=True, exist_ok=True)

# Autenticação lida automaticamente de ~/.cdsapirc ou variáveis CDSAPI_URL / CDSAPI_KEY
c = cdsapi.Client()

# Pode ser int ou string; aqui usamos int por praticidade
YEARS = [2024]  # ex.: [2020, 2021, 2022]

VARIABLES = [
    "2m_temperature",
    "total_precipitation",
]

# ============================================================
# FUNÇÕES AUXILIARES PARA DETECTAR TIPO DO ARQUIVO
# ============================================================


def file_magic(path: Path) -> bytes:
    """Lê os 4 primeiros bytes do arquivo para identificar o tipo."""
    with path.open("rb") as f:
        return f.read(4)


def is_zip(sig: bytes) -> bool:
    """Assinatura típica de ZIP: b'PK\\x03\\x04'."""
    return sig == b"PK\x03\x04"


def is_netcdf(sig: bytes) -> bool:
    """
    NetCDF clássico: b'CDF\\x01' ou b'CDF\\x02'
    NetCDF4/HDF5: começa com b'\\x89HDF'
    """
    return sig.startswith(b"CDF") or sig == b"\x89HDF"


# ============================================================
# FUNÇÃO PARA BAIXAR MÊS POR MÊS (TRATA ZIP / NETCDF)
# ============================================================


def baixar_mes(year, month, cidade=CIDADE_NOME, area=AREA_CIDADE):
    year_str = str(year)
    slug_cidade = cidade.lower().replace(" ", "_")
    print(f"\n⏳ Baixando {month}/{year_str} para {cidade}...")

    # --- Dias de cada mês ---
    days31 = [f"{d:02d}" for d in range(1, 32)]
    days30 = days31[:-1]
    days29 = days31[:29]
    days28 = days31[:28]

    feb_days = days29 if isleap(int(year)) else days28

    DAYS_BY_MONTH = {
        "01": days31, "02": feb_days, "03": days31, "04": days30,
        "05": days31, "06": days30, "07": days31, "08": days31,
        "09": days30, "10": days31, "11": days30, "12": days31,
    }

    # Nome final desejado (NetCDF)
    out_nc = OUTDIR / f"era5land_{year_str}_{month}_{slug_cidade}.nc"
    # Arquivo temporário (sem extensões "reais")
    tmp_out = OUTDIR / f"__tmp_era5land_{year_str}_{month}_{slug_cidade}.bin"

    if out_nc.exists():
        print(f"[skip] já existe: {out_nc.name}")
        return

    # ========================================================
    # 1) BAIXAR PARA ARQUIVO TEMPORÁRIO
    #    (sempre pedindo format='netcdf', mas tratando se vier ZIP)
    # ========================================================
    c.retrieve(
        "reanalysis-era5-land",
        {
            "format": "netcdf",  # o pedido é NetCDF, mas o servidor pode zipar
            "product_type": "reanalysis",
            "variable": VARIABLES,
            "year": year_str,
            "month": month,
            "day": DAYS_BY_MONTH[month],
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": area,
        },
        str(tmp_out),
    )

    # ========================================================
    # 2) DETECTAR O QUE VEIO E TRATAR
    # ========================================================
    try:
        sig = file_magic(tmp_out)

        if is_zip(sig):
            # Caso 1: resposta ZIP (arquivo "fantasiado" de .nc)
            print("   → resposta ZIP; extraindo .nc…")
            target_zip = tmp_out.with_suffix(".zip")
            tmp_out.rename(target_zip)

            with zipfile.ZipFile(target_zip, "r") as zf:
                members = [m for m in zf.namelist() if m.lower().endswith(".nc")]
                if not members:
                    raise RuntimeError(f"Nenhum .nc dentro de {target_zip.name}")

                # Extrai o primeiro .nc e renomeia para o nome final
                zf.extract(members[0], OUTDIR)
                extracted = OUTDIR / members[0]
                extracted.rename(out_nc)

            # Remove o zip após extrair
            target_zip.unlink(missing_ok=True)
            print(f"✅ extraído: {out_nc.name}")

        elif is_netcdf(sig):
            # Caso 2: já é NetCDF "de verdade" → só renomear
            tmp_out.rename(out_nc)
            print(f"✅ salvo: {out_nc.name}")

        else:
            # Caso 3: provavelmente HTML/erro (pequeno e assinatura estranha)
            size = tmp_out.stat().st_size
            tmp_out.unlink(missing_ok=True)
            raise RuntimeError(
                f"Resposta inválida para {year_str}-{month} "
                f"(assinatura {sig!r}, {size} bytes). "
                "Tente rebaixar esse mês."
            )

    except zipfile.BadZipFile:
        # Se o servidor avisou ZIP mas o conteúdo não é ZIP válido
        if tmp_out.exists():
            tmp_out.unlink(missing_ok=True)
        print(f"❌ ZIP inválido para {year_str}-{month}; tente novamente.")


# ============================================================
# EXECUTAR DOWNLOAD
# ============================================================

if __name__ == "__main__":
    for year in YEARS:
        for month in [f"{m:02d}" for m in range(1, 13)]:
            baixar_mes(year, month)

    print("\n🎉 Downloads concluídos (tratando ZIP/NetCDF automaticamente)!")

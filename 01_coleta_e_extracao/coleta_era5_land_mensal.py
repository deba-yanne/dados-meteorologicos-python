from calendar import isleap
import os
from pathlib import Path
import zipfile
import cdsapi

# --- Área do Maranhão [N, W, S, E] ---
AREA_MA = [-1.0, -48.9, -10.6, -41.8]

YEAR = 2018  # << mude o ano aqui

# Caminho relativo padrão (ou definido via variável de ambiente ERA5_OUTDIR)
BASE_DIR = Path(os.getenv("ERA5_OUTDIR", "dados/era5land"))
OUTDIR = BASE_DIR / f"{YEAR}"
OUTDIR.mkdir(parents=True, exist_ok=True)

# Autenticação lida automaticamente de ~/.cdsapirc ou variáveis CDSAPI_URL / CDSAPI_KEY
c = cdsapi.Client()

MONTHS = [f"{m:02d}" for m in range(1, 13)]
DAYS31 = [f"{d:02d}" for d in range(1, 32)]
DAYS30 = DAYS31[:-1]
DAYS29 = DAYS31[:29]
DAYS28 = DAYS31[:28]

FEB_DAYS = DAYS29 if isleap(YEAR) else DAYS28

DAYS_BY_MONTH = {
    "01": DAYS31, "02": FEB_DAYS, "03": DAYS31, "04": DAYS30,
    "05": DAYS31, "06": DAYS30, "07": DAYS31, "08": DAYS31,
    "09": DAYS30, "10": DAYS31, "11": DAYS30, "12": DAYS31,
}


def file_magic(path: Path) -> bytes:
    with path.open("rb") as f:
        return f.read(4)


def is_zip(sig: bytes) -> bool:
    return sig == b"PK\x03\x04"


def is_netcdf(sig: bytes) -> bool:
    # NetCDF clássico começa com b'CDF\x01' ou b'CDF\x02'
    # NetCDF4/HDF5 começa com b'\x89HDF'
    return sig.startswith(b"CDF") or sig == b"\x89HDF"


if __name__ == "__main__":
    for month in MONTHS:
        out_nc = OUTDIR / f"era5land_2m_temperature_{YEAR}_{month}_MA.nc"
        tmp_out = OUTDIR / f"__tmp_era5land_t2m_{YEAR}_{month}.bin"  # temporário

        if out_nc.exists():
            print(f"[skip] já existe: {out_nc.name}")
            continue

        print(f"[down] t2m {YEAR}-{month}")

        # 1) Baixar para arquivo temporário (sem extensão)
        c.retrieve(
            "reanalysis-era5-land",
            {
                "product_type": "reanalysis",
                "variable": ["2m_temperature"],
                "year": f"{YEAR}",
                "month": month,
                "day": DAYS_BY_MONTH[month],
                "time": [f"{h:02d}:00" for h in range(24)],
                "area": AREA_MA,
                "format": "netcdf",
            },
            str(tmp_out),
        )

        try:
            sig = file_magic(tmp_out)

            if is_zip(sig):
                # 2) Se veio ZIP, abrir e extrair o .nc
                print("   → resposta ZIP; extraindo .nc…")
                target_zip = tmp_out.with_suffix(".zip")
                tmp_out.rename(target_zip)

                with zipfile.ZipFile(target_zip, "r") as zf:
                    members = [m for m in zf.namelist() if m.lower().endswith(".nc")]
                    if not members:
                        raise RuntimeError(f"Nenhum .nc dentro de {target_zip.name}")
                    # extrai o primeiro .nc e renomeia para o nome final
                    zf.extract(members[0], OUTDIR)
                    extracted = OUTDIR / members[0]
                    extracted.rename(out_nc)

                target_zip.unlink(missing_ok=True)
                print(f"✅ extraído: {out_nc.name}")

            elif is_netcdf(sig):
                # 3) Se já é NetCDF, só renomear para .nc
                tmp_out.rename(out_nc)
                print(f"✅ salvo: {out_nc.name}")

            else:
                # 4) Provável HTML/erro → muito pequeno e não reconhecido
                size = tmp_out.stat().st_size
                tmp_out.unlink(missing_ok=True)
                raise RuntimeError(
                    f"Resposta inválida (assinatura {sig!r}, {size} bytes). "
                    f"Tente rebaixar {YEAR}-{month}."
                )

        except zipfile.BadZipFile:
            if tmp_out.exists():
                tmp_out.unlink(missing_ok=True)
            print(f"❌ ZIP inválido para {YEAR}-{month}; tente novamente.")
            continue

    print("🎯 Downloads concluídos.")

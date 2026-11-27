from calendar import isleap
import os
from pathlib import Path
import cdsapi

# Bounding box do Maranhão [N, W, S, E]
AREA_MA = [-1.0, -48.9, -10.6, -41.8]
YEAR = 2016  # << altere o ano desejado aqui

BASE_DIR = Path(os.getenv("ERA5_OUTDIR", "dados/era5land"))
OUTDIR = BASE_DIR / f"{YEAR}"
OUTDIR.mkdir(parents=True, exist_ok=True)

# Autenticação lida automaticamente de ~/.cdsapirc ou variáveis CDSAPI_URL / CDSAPI_KEY
c = cdsapi.Client()

# Variáveis: temperatura a 2m horária (K) e precipitação total horária (m)
VARS = ["2m_temperature", "total_precipitation"]

MONTHS = [f"{m:02d}" for m in range(1, 13)]
DAYS31 = [f"{d:02d}" for d in range(1, 32)]
DAYS30 = DAYS31[:-1]
DAYS_FEB = DAYS31[:29] if isleap(YEAR) else DAYS31[:28]

DAYS_BY_MONTH = {
    "01": DAYS31, "02": DAYS_FEB, "03": DAYS31, "04": DAYS30,
    "05": DAYS31, "06": DAYS30, "07": DAYS31, "08": DAYS31,
    "09": DAYS30, "10": DAYS31, "11": DAYS30, "12": DAYS31,
}

if __name__ == "__main__":
    for var in VARS:
        for month in MONTHS:
            target = OUTDIR / f"era5land_{var}_{YEAR}_{month}_MA.nc"
            if target.exists():
                print(f"[skip] já existe: {target}")
                continue

            print(f"[down] {var} {YEAR}-{month} → {target.name}")
            c.retrieve(
                "reanalysis-era5-land",
                {
                    "product_type": "reanalysis",
                    "variable": var,
                    "year": str(YEAR),
                    "month": month,
                    "day": DAYS_BY_MONTH[month],
                    "time": [f"{h:02d}:00" for h in range(24)],  # horário
                    "area": AREA_MA,  # N, W, S, E
                    "format": "netcdf",
                },
                str(target),
            )

    print("✅ Downloads concluídos.")

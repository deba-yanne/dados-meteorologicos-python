import os
from pathlib import Path
import zipfile

# Pasta onde estão os arquivos .nc (na verdade zipados)
# Pode ser ajustada via variável de ambiente ERA5_DATA_DIR ou editada aqui
DATA_DIR = Path(os.getenv("ERA5_DATA_DIR", "dados/era5_sucupira"))


def corrigir_arquivos_zipados(pasta: Path, padrao: str = "era5land_*.nc") -> None:
    if not pasta.exists():
        print(f"⚠️ Pasta não encontrada: {pasta}")
        return

    arquivos = list(pasta.glob(padrao))
    if not arquivos:
        print(f"ℹ️ Nenhum arquivo encontrado com o padrão '{padrao}' em {pasta}")
        return

    for path in arquivos:
        print(f"\nVerificando: {path.name}")

        # Se o arquivo for um ZIP disfarçado de .nc
        if zipfile.is_zipfile(path):
            print("→ É um ZIP disfarçado, vou descompactar...")
            tmp_nc = None

            try:
                with zipfile.ZipFile(path, "r") as z:
                    nomes = z.namelist()
                    print("   Conteúdo dentro do zip:", nomes)

                    # Procura o primeiro .nc lá dentro
                    alvo = next((nome for nome in nomes if nome.lower().endswith(".nc")), None)

                    if alvo is None:
                        print("   ⚠ Nenhum .nc encontrado dentro do zip, pulando.")
                        continue

                    # Extrai esse .nc para a pasta
                    tmp_nc = pasta / ("__tmp_" + Path(alvo).name)
                    print(f"   Extraindo {alvo} para {tmp_nc.name}...")
                    z.extract(alvo, pasta)
                    extraido = pasta / alvo
                    extraido.replace(tmp_nc)

                    # Remove subpastas vazias criadas caso 'alvo' tivesse caminho interno
                    parent_extraido = extraido.parent
                    while parent_extraido != pasta and parent_extraido.exists():
                        try:
                            parent_extraido.rmdir()
                            parent_extraido = parent_extraido.parent
                        except OSError:
                            break

                # Substitui o zip disfarçado pelo .nc verdadeiro
                print(f"   Substituindo {path.name} pelo NetCDF extraído...")
                tmp_nc.replace(path)
                print(f"✔ Arquivo corrigido: {path.name}")

            except Exception as e:
                if tmp_nc and tmp_nc.exists():
                    tmp_nc.unlink(missing_ok=True)
                print(f"❌ Erro ao processar {path.name}: {e}")

        else:
            print("→ Não é zip, ok.")


if __name__ == "__main__":
    corrigir_arquivos_zipados(DATA_DIR)

# Dados Meteorológicos em Python (ERA5-Land)

Scripts em Python para coleta automatizada, validação de arquivos e pós-processamento de dados climáticos da reanálise **ERA5-Land** (Copernicus Climate Data Store — CDS), com foco em municípios e recortes do **Maranhão**.

## Funcionalidades
- **Coleta automatizada via 'cdsapi':** Download mensal de variáveis como temperatura a 2m ('2m_temperature') e precipitação total ('total_precipitation').
- **Controle de calendário:** Cálculo automático da quantidade de dias de cada mês, incluindo fevereiro em anos bissextos.
- **Detecção e extração de ZIP/NetCDF:** Verificação da assinatura binária dos arquivos baixados para extrair '.nc' quando o servidor retorna um arquivo compactado.
- **Retomada segura:** Ignora meses/arquivos já baixados para evitar reprocessamento desnecessário.

## Estrutura dos Scripts (Coleta)
- 'coleta_era5_land_mensal.py': Download mensal horário de '2m_temperature' para o Maranhão com tratamento de ZIP/NetCDF.
- 'coleta_era5_land_variaveis_ma.py': Download de '2m_temperature' e 'total_precipitation' para o Maranhão.
- 'coleta_era5_land_recorte.py': Download mensal modularizado para recortes geográficos específicos.
- 'corrigir_netcdf_zipado.py': Utilitário para inspecionar arquivos `.nc` que vieram compactados em ZIP e extrair o NetCDF.

## Pré-requisitos e Configuração
1. Instale as dependências:
   '''bash
   pip install -r requirements.txt

# Implementação, Instrumentação e Análise de Algoritmos de Ordenação

Este repositório reúne a parte prática da atividade N1 de Algoritmos Avançados. A proposta do trabalho é comparar algoritmos de ordenação sobre os mesmos dados, registrar a execução com instrumentação, consolidar os resultados e deixar material suficiente para análise no relatório.

O projeto foi desenvolvido em Python 3.11+ e usa três algoritmos:

- `Insertion Sort`
- `Merge Sort`
- `QuickSort`

Cada execução produz tempo total, número de comparações, trocas ou movimentações, profundidade máxima de recursão no `QuickSort`, logs estruturados e arquivos consolidados em `CSV` e `JSON`.

## Estrutura

```text
project/
  data/
    README.md
    dataset_manifest.json
  datasets/
    dataset_1000.json
    dataset_5000.json
    dataset_10000.json
    dataset_50000.json
  logs/
    experiments.jsonl
  observability/
    otel-collector-config.yaml
    prometheus.yml
  report/
    assets/
  results/
    experiments.csv
    experiments.json
    summary.json
  sorting/
    __init__.py
    base.py
    insertion_sort.py
    mergesort.py
    quicksort.py
  telemetry/
    __init__.py
    logging_config.py
    metrics.py
    tracing.py
  utils/
    __init__.py
    counters.py
    data_generator.py
    data_loader.py
    results_writer.py
  commands.example.txt
  docker-compose.yml
  generate_datasets.py
  main.py
  requirements.txt
  run_experiments.py
```

## Requisitos

- Python `3.11+`
- `pip`
- `Docker` e `Docker Compose` apenas se você quiser subir a stack local de observabilidade

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Geração dos datasets

Os datasets são gerados uma única vez, com seed fixa, e ficam gravados em arquivos `JSON`.

```bash
python generate_datasets.py
```

Arquivos gerados:

- `datasets/dataset_1000.json`
- `datasets/dataset_5000.json`
- `datasets/dataset_10000.json`
- `datasets/dataset_50000.json`
- `data/dataset_manifest.json`

Se for necessário recriar os arquivos:

```bash
python generate_datasets.py --overwrite
```

## Execução dos experimentos

Para rodar todos os algoritmos nos tamanhos previstos no trabalho:

```bash
python run_experiments.py
```

Atalho equivalente:

```bash
python main.py
```

Executando apenas alguns algoritmos ou tamanhos:

```bash
python run_experiments.py --algorithms insertion_sort merge_sort --sizes 1000 5000
```

Executando mais de uma repetição por combinação:

```bash
python run_experiments.py --repetitions 3
```

## Observabilidade

O projeto foi preparado para funcionar de duas formas.

### Saída local simples

Sem depender de infraestrutura adicional, a execução já grava:

- `logs/experiments.jsonl`
- `results/experiments.csv`
- `results/experiments.json`
- `results/summary.json`

Esse caminho já é suficiente para montar tabelas, gráficos e registrar evidências no relatório.

Se as bibliotecas de OpenTelemetry não estiverem instaladas no ambiente, a execução continua normalmente e mantém essa saída local.

### Exportação OTLP local

Se quiser testar traces e métricas em uma stack local:

```bash
docker compose up -d
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
export OTEL_EXPORTER_OTLP_INSECURE=true
python run_experiments.py
```

Serviços esperados:

- Grafana: `http://localhost:3000`
- Prometheus: `http://localhost:9090`
- Jaeger: `http://localhost:16686`

Credenciais padrão do Grafana:

- usuário: `admin`
- senha: `admin`

## Resultados e relatório

Os principais arquivos de saída ficam nestes diretórios:

- `datasets/`: conjuntos de dados usados nos testes
- `results/`: resultados consolidados das execuções
- `logs/`: logs estruturados
- `report/assets/`: gráficos e imagens que podem ser usados como evidência visual

Importante:

- `python run_experiments.py` gera `results/` e `logs/`

Arquivos esperados:

- `report/assets/`

## Decisões adotadas

- os três algoritmos usam a mesma interface: `sort(data: list[int]) -> dict`
- os datasets são gravados em `JSON` e recarregados antes de cada execução
- a implementação não usa `sorted()` nem `list.sort()`
- o vetor final é validado antes de o resultado ser aceito
- `swaps` representa trocas e movimentações de elementos
- `QuickSort` registra profundidade máxima de recursão

## Relação com a atividade

O projeto cobre a parte prática pedida na N1:

- implementa os três algoritmos usados na comparação
- executa todos sobre os mesmos conjuntos de dados
- evita viés recarregando o dataset do arquivo antes de cada ordenação
- registra tempo, tamanho da entrada, algoritmo, comparações, trocas e anomalias
- produz arquivos reaproveitáveis para gráficos, tabelas e análise crítica
- deixa a exportação para observabilidade local pronta, sem tornar a execução básica complexa

O ajuste do PDI, as evidências visuais e a análise final continuam sendo parte da entrega da atividade, mas aparecem fora do código-fonte deste repositório.

## Limitações

- `Insertion Sort` pode demorar bastante em `50000` elementos, o que é esperado pelo custo `O(n²)`
- a criação de dashboards no Grafana depende de configuração manual
- o projeto gera os dados consolidados, mas não substitui a escrita da análise crítica no relatório
- o comportamento observado depende do ambiente em que os testes forem executados

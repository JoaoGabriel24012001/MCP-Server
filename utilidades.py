"""
Utilidades para carregar e consultar ADRs (Architecture Decision Records)
a partir de um arquivo Markdown como `Decisoes_Arquiteturais_ADRs.md`.

Contrato preservado para uso com o módulo `adrs.py`:
    - `carregar_adrs(arquivo)` devolve a tupla `(carregadas: bool, adrs: dict)`.
    - Cada ADR é um `dict` com as chaves: id, titulo, requisitos, contexto,
      decisao, consequencias_positivas, consequencias_negativas.
    - O dicionário externo usa o id da ADR como chave (ex.: "ADR-03").

Estrutura esperada de cada ADR no Markdown:

    ## ADR-NN: Título da decisão

    **Requisitos relacionados:** RNFxx, RNFyy, ...

    ### Contexto
    ...

    ### Decisão
    ...

    ### Consequências

    **Positivas:**
    - ...

    **Negativas:**
    - ...

    ---
"""

import logging
import re

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Extratores internos
# ---------------------------------------------------------------------------

def _extrair_secao(bloco, inicio, fim=None):
    """Devolve o conteúdo entre `### inicio` e `### fim` (ou até o fim do bloco)."""
    if fim:
        padrao = rf"###\s+{re.escape(inicio)}\s*\n(.*?)(?=\n###\s+{re.escape(fim)}\b|\Z)"
    else:
        padrao = rf"###\s+{re.escape(inicio)}\s*\n(.*?)\Z"
    m = re.search(padrao, bloco, re.DOTALL)
    return m.group(1).strip() if m else ""


def _extrair_itens(texto, rotulo):
    """Extrai itens de uma lista marcada por um rótulo em negrito (ex.: **Positivas:**)."""
    padrao = rf"\*\*{re.escape(rotulo)}:\*\*\s*\n(.*?)(?=\n\*\*[^*]+:\*\*|\Z)"
    m = re.search(padrao, texto, re.DOTALL)
    if not m:
        return []
    itens = []
    for linha in m.group(1).splitlines():
        linha = linha.strip()
        if linha.startswith("- "):
            itens.append(linha[2:].strip())
    return itens


def _extrair_requisitos(bloco):
    """Lê a linha `**Requisitos relacionados:** ...` e divide-a em itens."""
    m = re.search(r"\*\*Requisitos relacionados:\*\*\s*(.+)", bloco)
    if not m:
        return []
    linha = m.group(1).strip().rstrip(".")
    partes = re.split(r",\s*|\s+e\s+", linha)
    return [p.strip() for p in partes if p.strip()]


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def separar_adrs(conteudo):
    """Recebe o conteúdo Markdown e devolve um `dict` {id: adr_dict}."""
    padrao_bloco = r"(##\s+ADR-\d+:.*?)(?=\n##\s+ADR-\d+:|\Z)"
    blocos = re.findall(padrao_bloco, conteudo, re.DOTALL)

    adrs = {}
    for bloco in blocos:
        cabec = re.search(r"##\s+(ADR-\d+):\s*(.+)", bloco)
        if not cabec:
            continue

        identificador = cabec.group(1).strip()
        titulo = cabec.group(2).strip()
        consequencias = _extrair_secao(bloco, "Consequências")

        adrs[identificador] = {
            "id": identificador,
            "titulo": titulo,
            "requisitos": _extrair_requisitos(bloco),
            "contexto": _extrair_secao(bloco, "Contexto", fim="Decisão"),
            "decisao": _extrair_secao(bloco, "Decisão", fim="Consequências"),
            "consequencias_positivas": _extrair_itens(consequencias, "Positivas"),
            "consequencias_negativas": _extrair_itens(consequencias, "Negativas"),
        }

    return adrs


def carregar_adrs(arquivo):
    """Carrega ADRs de um arquivo Markdown.

    Devolve `(carregadas, adrs)`:
        - `carregadas` (bool): True se a leitura e o parsing produziram ao menos uma ADR.
        - `adrs` (dict): {id: adr_dict}. Dicionário vazio em caso de falha.
    """
    try:
        with open(arquivo, "r", encoding="utf-8") as f:
            adrs = separar_adrs(f.read())
    except FileNotFoundError:
        logger.error("Arquivo de ADRs não encontrado: %s", arquivo)
        return False, {}
    except OSError as e:
        logger.error("Erro de I/O ao ler %s: %s", arquivo, e)
        return False, {}
    except Exception as e:
        logger.exception("Falha inesperada ao carregar ADRs: %s", e)
        return False, {}

    if not adrs:
        logger.warning("Nenhuma ADR encontrada em %s", arquivo)
        return False, {}

    return True, adrs


def listar_adrs(adrs):
    """Devolve [(id, titulo), ...] ordenado pelo identificador."""
    return [(adr["id"], adr["titulo"]) for adr in sorted(adrs.values(), key=lambda a: a["id"])]


def obter_adr(adrs, identificador):
    """Busca por id exato ou apenas pelo número (ex.: "ADR-03" ou "3"). Devolve `None` se não existir."""
    if identificador in adrs:
        return adrs[identificador]
    if isinstance(identificador, str) and identificador.isdigit():
        chave = f"ADR-{int(identificador):02d}"
        return adrs.get(chave)
    return None


def buscar_adrs(adrs, termo):
    """Devolve ADRs cujo texto (qualquer campo) contém o termo, caso-insensitivo."""
    alvo = termo.lower()
    achados = []
    for adr in adrs.values():
        campos = [
            adr["titulo"],
            adr["contexto"],
            adr["decisao"],
            " ".join(adr["requisitos"]),
            " ".join(adr["consequencias_positivas"]),
            " ".join(adr["consequencias_negativas"]),
        ]
        if any(alvo in c.lower() for c in campos):
            achados.append(adr)
    return sorted(achados, key=lambda a: a["id"])


def filtrar_por_requisito(adrs, requisito):
    """Devolve ADRs relacionadas a um requisito específico (ex.: 'RNF21')."""
    req = requisito.upper()
    return sorted(
        [adr for adr in adrs.values() if any(req in r.upper() for r in adr["requisitos"])],
        key=lambda a: a["id"],
    )

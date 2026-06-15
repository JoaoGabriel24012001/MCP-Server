from mcp.server.fastmcp import FastMCP
from utilidades import *
from ia import *
import os

import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)

ARQUIVO_ADRs = "Arquiterura\\Decisoes_Arquiteturais_ADRs.md"

NAME = "arch-IA"
mcp = FastMCP(NAME)
logger = logging.getLogger(NAME)

adrs = None
global adrs_carregadas
adrs_carregadas = False

global ai_connection 
ai_connection = None

load_dotenv()

def conectar_ia():
    global ai_connection

    if ai_connection == None:
        gemini_key = os.getenv("GEMINI_API_KEY")

        ai_connection = conectar_gemini(gemini_key)

    return ai_connection

def iniciar_adrs():
    global adrs
    global adrs_carregadas

    if not adrs or len(adrs) == 0:
        adrs_carregadas, adrs = carregar_adrs(ARQUIVO_ADRs)
        if adrs_carregadas:
            logger.info("adrs carregadas com sucesso")
        else:
            logger.error("não foi possível carregar as adrs")

    return adrs_carregadas, adrs    

@mcp.tool(name="decisoes_arquiteturais", title="lista de decisoes arquiteturais", description="retorna a lista completa de decisoes arquiteturais")
def get_adrs():
    decisoes = []

    carregadas, adrs = iniciar_adrs()
    if carregadas:
        for adr in adrs.values():
            decisoes.append({
                "id": adr["id"],
                "titulo": adr["titulo"]
            })

    return decisoes

@mcp.tool(
    name="decisao_arquitetural", 
    title="lista detalhes de uma decisao arquitetural", 
    description="retorna a lista de detalhes sobre uma decisao arquitetural")
def get_detalhes_adr(id_adr):
    detalhes = {}    
    
    carregadas, adrs = iniciar_adrs()
    if carregadas:
        detalhes = adrs[id_adr]

    return detalhes

@mcp.tool(
    name="buscar_em_adrs",
    title="busca textual em ADRs",
    description="recebe um termo (string) e retorna os ADRs em que esse termo aparece (busca case-insensitive sobre titulo, contexto, decisao, requisitos e consequencias)"
)
def buscar_em_adrs_tool(termo: str):
    resultados = []

    carregadas, adrs = iniciar_adrs()
    if not carregadas:
        return resultados

    encontrados = buscar_adrs(adrs, termo)
    for adr in encontrados:
        # indica em quais campos o termo apareceu para facilitar a interpretacao
        alvo = termo.lower()
        campos_com_termo = []
        if alvo in adr["titulo"].lower():
            campos_com_termo.append("titulo")
        if alvo in adr["contexto"].lower():
            campos_com_termo.append("contexto")
        if alvo in adr["decisao"].lower():
            campos_com_termo.append("decisao")
        if any(alvo in r.lower() for r in adr["requisitos"]):
            campos_com_termo.append("requisitos")
        if any(alvo in c.lower() for c in adr["consequencias_positivas"]):
            campos_com_termo.append("consequencias_positivas")
        if any(alvo in c.lower() for c in adr["consequencias_negativas"]):
            campos_com_termo.append("consequencias_negativas")

        resultados.append({
            "id": adr["id"],
            "titulo": adr["titulo"],
            "campos_com_termo": campos_com_termo,
        })

    return {
        "termo": termo,
        "total_encontrados": len(resultados),
        "adrs": resultados,
    }


@mcp.tool(
    name="auditar_proposta",
    title="auditar proposta de implementacao",
    description="recebe uma descricao em linguagem natural de uma proposta de implementacao e devolve, para cada ADR, se a proposta RESPEITA, VIOLA ou e NEUTRA em relacao a ela, com justificativa (usa IA)"
)
def auditar_proposta_tool(descricao: str):
    carregadas, adrs = iniciar_adrs()
    if not carregadas:
        return {"erro": "nao foi possivel carregar as ADRs"}

    auditoria = ia_auditar_proposta(conectar_ia(), adrs, descricao)
    return auditoria


if __name__ == "__main__":
    import sys
    if sys.stdin.isatty():
        print(
            "adrs.py é um servidor MCP e deve ser iniciado pelo cliente MCP,\n"
            "não diretamente no terminal.\n\n"
            "Para testar as ferramentas, execute: python cliente_mcp.py",
            file=sys.stderr,
        )
        sys.exit(1)
    try:
        iniciar_adrs()
        mcp.run()
    except Exception as e:
        raise
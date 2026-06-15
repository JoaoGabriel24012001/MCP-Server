from google import genai
import json

from dotenv import load_dotenv
import os
import re

MODEL = "gemini-2.5-flash-lite"

def conectar_gemini(key):
    client = genai.Client(api_key=key)
    return client

def ia_auditar_proposta(connection, adrs, descricao_proposta):
    """
    Audita uma proposta de implementacao contra um conjunto de ADRs.

    Para cada ADR informada, a IA classifica a proposta como RESPEITA, VIOLA
    ou NEUTRA, com uma justificativa breve.

    Parametros:
        connection: cliente do Gemini (retorno de `conectar_gemini`).
        adrs: dict {id: adr_dict}, no formato produzido por `carregar_adrs`.
        descricao_proposta: texto livre descrevendo a proposta a ser auditada.

    Retorno:
        dict no formato:
            {
                "proposta": "...",
                "auditoria": [
                    {"adr_id": "ADR-XX", "adr_titulo": "...",
                     "classificacao": "RESPEITA|VIOLA|NEUTRA",
                     "justificativa": "..."},
                    ...
                ],
                "resumo": {"respeita": N, "viola": N, "neutra": N}
            }
    """
    # Serializa as ADRs em um formato compacto para o prompt
    linhas = []
    for adr in sorted(adrs.values(), key=lambda a: a["id"]):
        linhas.append(f"- {adr['id']}: {adr['titulo']}")
        linhas.append(f"  Contexto: {adr['contexto']}")
        linhas.append(f"  Decisao: {adr['decisao']}")
        if adr["requisitos"]:
            linhas.append(f"  Requisitos relacionados: {', '.join(adr['requisitos'])}")
    adrs_texto = "\n".join(linhas)

    prompt = f"""
    Voce e um auditor de arquitetura de software. Sua tarefa e avaliar uma
    proposta de implementacao contra um conjunto de Architecture Decision
    Records (ADRs).

    Proposta de implementacao:
    \"\"\"
    {descricao_proposta}
    \"\"\"

    ADRs do projeto:
    {adrs_texto}

    Para cada ADR listada acima, classifique a proposta como:
    - RESPEITA: a proposta esta em conformidade com a decisao.
    - VIOLA: a proposta contradiz a decisao.
    - NEUTRA: a proposta nao impacta a decisao.

    Restricoes:
    - Forneca uma justificativa de uma a duas frases para cada classificacao.
    - Retorne APENAS um objeto JSON valido, sem comentarios nem texto extra.
    - O JSON deve ter a seguinte estrutura:
    {{
      "proposta": "...",
      "auditoria": [
        {{
          "adr_id": "ADR-XX",
          "adr_titulo": "...",
          "classificacao": "RESPEITA",
          "justificativa": "..."
        }}
      ],
      "resumo": {{ "respeita": 0, "viola": 0, "neutra": 0 }}
    }}
    """

    response = connection.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    texto = response.text
    match = re.search(r'\{.*\}', texto, re.DOTALL)
    if not match:
        raise ValueError(f"Resposta da IA nao contem JSON valido: {texto}")
    auditoria = json.loads(match.group(0))

    return auditoria


if __name__ == "__main__":
    from utilidades import carregar_adrs

    load_dotenv()
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise RuntimeError("GEMINI_API_KEY nao definida. Configure no arquivo .env.")

    # Carrega as ADRs reais do projeto
    ARQUIVO_ADRs = os.path.join("Arquiterura", "Decisoes_Arquiteturais_ADRs.md")
    carregadas, adrs = carregar_adrs(ARQUIVO_ADRs)
    if not carregadas:
        raise RuntimeError(f"Nao foi possivel carregar as ADRs de {ARQUIVO_ADRs}")

    # Proposta de teste com violacoes claras de ADR-05 e ADR-06
    PROPOSTA_TESTE = (
        "Vou guardar o PDF do comprovante da atividade como coluna BYTEA na "
        "propria tabela de atividades, e vou armazenar as senhas dos usuarios "
        "em texto puro para facilitar o login."
    )

    connection = conectar_gemini(gemini_key)
    auditoria = ia_auditar_proposta(connection, adrs, PROPOSTA_TESTE)

    print(f"auditoria: {json.dumps(auditoria, indent=2, ensure_ascii=False)}")

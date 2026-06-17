"""
Cliente MCP para as ferramentas do servidor adrs.py
(Arquitetura de Software - IFBA).

Ferramentas disponiveis:
    1. decisoes_arquiteturais()          -> lista resumida de todas as ADRs
    2. decisao_arquitetural(id_adr)      -> detalhes de uma ADR especifica
    3. buscar_em_adrs(termo)             -> busca textual, SEM IA
    4. auditar_proposta(descricao)       -> auditoria de proposta, COM IA

O cliente conecta ao servidor MCP local (adrs.py) por stdio, lista TODAS as
ferramentas disponiveis e as expoe ao agente Gemini.
"""

from mcp.client.stdio import stdio_client
from mcp import ClientSession as session, StdioServerParameters as session_parameters
from google.genai import types
from ia import conectar_gemini, MODEL

from dotenv import load_dotenv
import asyncio
import os


SYSTEM_PROMPT = """
Voce e um arquiteto de software que ajuda desenvolvedores a interpretar e
respeitar as decisoes arquiteturais (ADRs) de um projeto.

Voce dispoe das ferramentas:

1. `decisoes_arquiteturais()` - retorna a lista resumida (id e titulo) de
   todas as ADRs cadastradas. Use-a quando o usuario quiser saber quais
   decisoes existem no projeto.

2. `decisao_arquitetural(id_adr)` - retorna todos os detalhes de uma ADR
   especifica dado o seu id. Use-a para aprofundar em uma decisao
   encontrada pela listagem ou pela busca.

3. `buscar_em_adrs(termo)` - busca textual case-insensitive em todos os
   campos das ADRs. Use-a quando o usuario pedir para encontrar ADRs que
   mencionem algum conceito, tecnologia, padrao ou termo especifico.

4. `auditar_proposta(descricao)` - recebe uma descricao em linguagem
   natural de uma proposta de implementacao e devolve, para cada ADR, se
   a proposta RESPEITA, VIOLA ou e NEUTRA em relacao a ela, com
   justificativa. Use-a quando o usuario descrever um plano tecnico ou
   pedir avaliacao de uma proposta.

Regras:
- Escolha a ferramenta mais adequada ao tipo de pedido do usuario.
- Combine ferramentas quando necessario (ex.: listar, depois detalhar).
- Apos receber o resultado da ferramenta, apresente-o ao usuario de forma
  clara e organizada, sem inventar informacoes que nao estejam no retorno
   e mostrando toda a resposta que a ferramenta fornecer.
- Se o pedido nao puder ser respondido com nenhuma das ferramentas,
  diga isso explicitamente.
"""


PROMPTS = [
    # Demonstra a Tool 2 (busca textual, sem IA)
    "Quais ADRs do projeto mencionam o termo 'Spring'?",

    # Demonstra a Tool 1 (auditoria com IA) - cenario com violacoes claras
    (
        "Tenho a seguinte proposta de implementacao e quero que voce a "
        "audite contra as ADRs do projeto: 'vou guardar o PDF do "
        "comprovante da atividade como coluna BYTEA na propria tabela de "
        "atividades, e vou armazenar as senhas dos usuarios em texto puro "
        "para facilitar o login. Para os relatorios extensos vou gerar "
        "tudo de forma sincrona dentro do endpoint HTTP'."
    ),
]


async def executar_prompt(ai_connection, prompt):
    params = session_parameters(command="python", args=["adrs.py"])
    async with stdio_client(params) as (read, write):
        async with session(read, write) as s:
            await s.initialize()

            tool_list = await s.list_tools()
            tools_filtradas = tool_list.tools

            print(f"\n{'='*72}")
            print(f"PROMPT: {prompt}")
            print(f"{'='*72}")
            print(f"Ferramentas expostas ao agente: "
                  f"{[t.name for t in tools_filtradas]}")

            function_declarations = [
                types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters=tool.inputSchema
                )
                for tool in tools_filtradas
            ]
            gemini_tools = [types.Tool(function_declarations=function_declarations)]

            contents = [
                types.Content(role="user", parts=[types.Part(text=prompt)])
            ]

            # Loop ate o agente nao precisar mais de tools
            while True:
                response = ai_connection.models.generate_content(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        tools=gemini_tools
                    )
                )

                candidate = response.candidates[0]
                parts = candidate.content.parts if candidate.content and candidate.content.parts else []
                function_calls = [part for part in parts if part.function_call]

                if not function_calls:
                    print(f"\n--- RESPOSTA FINAL DO AGENTE ---")
                    print(response.text)
                    break

                contents.append(candidate.content)

                # Executa todas as tools do turno antes de devolver ao agente
                tool_response_parts = []
                for part in function_calls:
                    fc = part.function_call
                    print(f"\n>> agente chamou '{fc.name}' com args={dict(fc.args)}")
                    tool_response = await s.call_tool(
                        name=fc.name,
                        arguments=dict(fc.args)
                    )
                    print(f"<< retorno recebido (tamanho: "
                          f"{len(str(tool_response.content))} chars)")

                    tool_response_parts.append(
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=fc.name,
                                response={"result": str(tool_response.content)}
                            )
                        )
                    )

                contents.append(
                    types.Content(role="user", parts=tool_response_parts)
                )


async def main():
    load_dotenv()
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise RuntimeError(
            "GEMINI_API_KEY nao definida. Configure no arquivo .env."
        )

    ai_connection = conectar_gemini(gemini_key)

    for prompt in PROMPTS:
        await executar_prompt(ai_connection, prompt)


if __name__ == "__main__":
    asyncio.run(main())

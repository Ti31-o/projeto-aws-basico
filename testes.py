#!/usr/bin/env python3
"""
Testes automatizados do projeto — rodam só no modo demo.

Não precisam de conta AWS, de internet nem do boto3 instalado.
Cada teste usa uma pasta temporária, então nada fica para trás.

Como rodar:
    python3 testes.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

# Garante que o Python encontre o app.py que está nesta mesma pasta.
sys.path.insert(0, str(Path(__file__).parent))

from app import ArmazenamentoDemo, ErroArquivoNaoEncontrado
from lambda_function import lambda_handler

# Contadores simples para o relatório final.
total = 0
passaram = 0


def verificar(descricao, condicao):
    """Registra o resultado de uma verificação e mostra na tela."""
    global total, passaram
    total += 1
    if condicao:
        passaram += 1
        print(f"  OK    {descricao}")
    else:
        print(f"  FALHA {descricao}")


def testar_upload_listar_baixar_apagar():
    print("Teste 1: upload, listar, baixar e apagar (modo demo)")
    with tempfile.TemporaryDirectory() as pasta_temp:
        pasta_temp = Path(pasta_temp)
        demo = ArmazenamentoDemo(pasta=pasta_temp / "bucket")

        # Cria um arquivo local para enviar.
        arquivo_local = pasta_temp / "notas.txt"
        arquivo_local.write_text("Olá, AWS!\n", encoding="utf-8")

        # Upload
        nome = demo.upload(str(arquivo_local))
        verificar("upload retorna o nome do arquivo", nome == "notas.txt")

        # Listar
        arquivos = demo.listar()
        verificar("listar mostra 1 arquivo", len(arquivos) == 1)
        verificar(
            "listar mostra o nome certo",
            arquivos and arquivos[0]["nome"] == "notas.txt",
        )
        verificar(
            "listar mostra o tamanho certo",
            arquivos and arquivos[0]["tamanho"] == len("Olá, AWS!\n".encode()),
        )

        # Baixar para outro lugar e conferir o conteúdo.
        destino = pasta_temp / "baixado.txt"
        demo.baixar("notas.txt", str(destino))
        verificar(
            "baixar traz o conteúdo igual ao original",
            destino.read_text(encoding="utf-8") == "Olá, AWS!\n",
        )

        # Apagar
        demo.apagar("notas.txt")
        verificar("apagar esvazia o bucket", demo.listar() == [])


def testar_arquivo_inexistente():
    print("Teste 2: arquivo inexistente gera erro claro")
    with tempfile.TemporaryDirectory() as pasta_temp:
        demo = ArmazenamentoDemo(pasta=Path(pasta_temp) / "bucket")

        try:
            demo.baixar("nao-existe.txt")
            verificar("baixar inexistente levanta erro", False)
        except ErroArquivoNaoEncontrado:
            verificar("baixar inexistente levanta erro", True)

        try:
            demo.apagar("nao-existe.txt")
            verificar("apagar inexistente levanta erro", False)
        except ErroArquivoNaoEncontrado:
            verificar("apagar inexistente levanta erro", True)

        try:
            demo.upload("/caminho/que/nao/existe.txt")
            verificar("upload de arquivo local inexistente levanta erro", False)
        except ErroArquivoNaoEncontrado:
            verificar("upload de arquivo local inexistente levanta erro", True)


def testar_lambda():
    print("Teste 3: função Lambda com evento de exemplo do S3")
    evento = {
        "Records": [
            {
                "s3": {
                    "bucket": {"name": "meu-bucket-de-estudo"},
                    "object": {"key": "relatorio+final.pdf", "size": 2048},
                }
            }
        ]
    }
    resposta = lambda_handler(evento, None)
    verificar("lambda responde statusCode 200", resposta["statusCode"] == 200)
    verificar(
        "lambda decodifica o nome do arquivo",
        "relatorio final.pdf" in resposta["body"],
    )
    verificar("lambda registra o tamanho", "2048" in resposta["body"])


def testar_cli_demo():
    print("Teste 4: comandos da CLI no modo demo (ponta a ponta)")
    pasta_projeto = Path(__file__).parent
    with tempfile.TemporaryDirectory() as pasta_temp:
        arquivo = Path(pasta_temp) / "teste-cli.txt"
        arquivo.write_text("conteúdo de teste\n", encoding="utf-8")

        def rodar(*argumentos):
            return subprocess.run(
                [sys.executable, str(pasta_projeto / "app.py"), "--demo",
                 *argumentos],
                capture_output=True,
                text=True,
                cwd=pasta_temp,
            )

        r = rodar("upload", str(arquivo))
        verificar("CLI upload funciona", r.returncode == 0
                  and "Upload concluído" in r.stdout)

        r = rodar("listar")
        verificar("CLI listar mostra o arquivo",
                  r.returncode == 0 and "teste-cli.txt" in r.stdout)

        r = rodar("baixar", "teste-cli.txt", str(Path(pasta_temp) / "copia.txt"))
        verificar("CLI baixar funciona", r.returncode == 0
                  and (Path(pasta_temp) / "copia.txt").exists())

        r = rodar("apagar", "teste-cli.txt")
        verificar("CLI apagar funciona", r.returncode == 0
                  and "Arquivo apagado" in r.stdout)

        r = rodar("baixar", "teste-cli.txt")
        verificar("CLI baixar apagado dá erro (código 1)",
                  r.returncode == 1 and "Erro" in r.stdout)


if __name__ == "__main__":
    testar_upload_listar_baixar_apagar()
    testar_arquivo_inexistente()
    testar_lambda()
    testar_cli_demo()

    print()
    print(f"Resultado: {passaram}/{total} verificações passaram.")
    sys.exit(0 if passaram == total else 1)

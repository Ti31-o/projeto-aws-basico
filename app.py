#!/usr/bin/env python3
"""
Gerenciador de arquivos no Amazon S3 — projeto básico de estudo de AWS.

O que este programa faz:
    - upload  : envia um arquivo do seu computador para o bucket
    - listar  : mostra os arquivos que estão no bucket
    - baixar  : baixa um arquivo do bucket para o seu computador
    - apagar  : remove um arquivo do bucket

Dois modos de funcionamento:
    1. Modo demo (--demo): NÃO precisa de conta AWS nem de internet.
       Ele simula o S3 usando uma pasta local chamada "demo_bucket/".
       É o melhor jeito de começar: rode, veja funcionando, leia o código.
    2. Modo real (sem --demo): usa a biblioteca boto3 para falar com o
       Amazon S3 de verdade. Precisa de conta AWS, de um bucket criado
       e das credenciais configuradas no computador (veja o README.md).
       As credenciais NUNCA ficam escritas neste código.

Exemplos de uso:
    python3 app.py --demo upload notas.txt
    python3 app.py --demo listar
    python3 app.py --demo baixar notas.txt
    python3 app.py --demo apagar notas.txt

    # Modo real (depois de configurar a AWS, veja o README):
    python3 app.py --bucket nome-do-meu-bucket upload notas.txt
    python3 app.py --bucket nome-do-meu-bucket listar
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

# Pasta local que simula o bucket no modo demo.
PASTA_DEMO = Path(__file__).parent / "demo_bucket"


class ErroArquivoNaoEncontrado(Exception):
    """Erro lançado quando o arquivo pedido não existe no bucket."""


# ---------------------------------------------------------------------------
# Modo demo: simula o S3 com uma pasta local
# ---------------------------------------------------------------------------
class ArmazenamentoDemo:
    """
    Simulação simples do Amazon S3 usando uma pasta do computador.

    Cada "objeto" do bucket é só um arquivo dentro da pasta demo_bucket/.
    Assim você aprende os comandos sem precisar de conta na AWS.
    """

    def __init__(self, pasta=PASTA_DEMO):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)

    def upload(self, caminho_arquivo):
        """Copia um arquivo local para dentro da pasta que simula o bucket."""
        origem = Path(caminho_arquivo)
        if not origem.is_file():
            raise ErroArquivoNaoEncontrado(
                f"Arquivo local não encontrado: {caminho_arquivo}"
            )
        destino = self.pasta / origem.name
        shutil.copyfile(origem, destino)
        return origem.name

    def listar(self):
        """Retorna a lista de arquivos do bucket simulado, com o tamanho."""
        arquivos = []
        for item in sorted(self.pasta.iterdir()):
            if item.is_file():
                arquivos.append({"nome": item.name, "tamanho": item.stat().st_size})
        return arquivos

    def baixar(self, nome, destino=None):
        """Copia um arquivo do bucket simulado para o computador."""
        origem = self.pasta / nome
        if not origem.is_file():
            raise ErroArquivoNaoEncontrado(
                f"Arquivo não encontrado no bucket: {nome}"
            )
        destino = Path(destino) if destino else Path.cwd() / nome
        shutil.copyfile(origem, destino)
        return str(destino)

    def apagar(self, nome):
        """Remove um arquivo do bucket simulado."""
        alvo = self.pasta / nome
        if not alvo.is_file():
            raise ErroArquivoNaoEncontrado(
                f"Arquivo não encontrado no bucket: {nome}"
            )
        alvo.unlink()
        return nome


# ---------------------------------------------------------------------------
# Modo real: fala com o Amazon S3 de verdade usando boto3
# ---------------------------------------------------------------------------
class ArmazenamentoS3:
    """
    Acesso real ao Amazon S3 com a biblioteca boto3.

    Repare que o boto3 só é importado aqui dentro (import "preguiçoso"):
    assim o modo demo e os testes funcionam mesmo sem o boto3 instalado.

    As credenciais NÃO ficam no código. O boto3 procura sozinho, nesta ordem:
      1. variáveis de ambiente (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY...)
      2. arquivo ~/.aws/credentials (criado pelo comando "aws configure")
      3. perfil padrão do AWS CLI
    Veja o passo a passo completo no README.md.
    """

    def __init__(self, nome_bucket):
        if not nome_bucket:
            raise ValueError(
                "Informe o nome do bucket com --bucket ou na variável "
                "de ambiente AWS_S3_BUCKET."
            )
        try:
            import boto3  # import preguiçoso: só no modo real
        except ImportError:
            raise RuntimeError(
                "A biblioteca boto3 não está instalada. "
                "Instale com: pip install -r requirements.txt"
            )
        self.bucket = nome_bucket
        self.s3 = boto3.client("s3")

    def upload(self, caminho_arquivo):
        """Envia um arquivo local para o bucket no S3."""
        origem = Path(caminho_arquivo)
        if not origem.is_file():
            raise ErroArquivoNaoEncontrado(
                f"Arquivo local não encontrado: {caminho_arquivo}"
            )
        # upload_file(caminho_local, bucket, nome_do_objeto_no_bucket)
        self.s3.upload_file(str(origem), self.bucket, origem.name)
        return origem.name

    def listar(self):
        """Lista os objetos do bucket usando a chamada list_objects_v2."""
        resposta = self.s3.list_objects_v2(Bucket=self.bucket)
        arquivos = []
        for objeto in resposta.get("Contents", []):
            arquivos.append(
                {"nome": objeto["Key"], "tamanho": objeto["Size"]}
            )
        return arquivos

    def baixar(self, nome, destino=None):
        """Baixa um objeto do bucket para o computador."""
        destino = Path(destino) if destino else Path.cwd() / nome
        try:
            self.s3.download_file(self.bucket, nome, str(destino))
        except self.s3.exceptions.ClientError:
            raise ErroArquivoNaoEncontrado(
                f"Arquivo não encontrado no bucket: {nome}"
            )
        return str(destino)

    def apagar(self, nome):
        """Remove um objeto do bucket."""
        # O S3 não avisa se o objeto não existir ao apagar,
        # então conferimos antes com head_object.
        try:
            self.s3.head_object(Bucket=self.bucket, Key=nome)
        except self.s3.exceptions.ClientError:
            raise ErroArquivoNaoEncontrado(
                f"Arquivo não encontrado no bucket: {nome}"
            )
        self.s3.delete_object(Bucket=self.bucket, Key=nome)
        return nome


# ---------------------------------------------------------------------------
# Interface de linha de comando (CLI)
# ---------------------------------------------------------------------------
def criar_parser():
    parser = argparse.ArgumentParser(
        description="Gerenciador de arquivos no Amazon S3 (projeto de estudo)."
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="usa o modo demo (pasta local), sem conta AWS",
    )
    parser.add_argument(
        "--bucket",
        default=os.environ.get("AWS_S3_BUCKET"),
        help="nome do bucket S3 (modo real). "
        "Também pode vir da variável de ambiente AWS_S3_BUCKET.",
    )

    sub = parser.add_subparsers(dest="comando", required=True)

    p_upload = sub.add_parser("upload", help="envia um arquivo para o bucket")
    p_upload.add_argument("arquivo", help="caminho do arquivo local")

    sub.add_parser("listar", help="lista os arquivos do bucket")

    p_baixar = sub.add_parser("baixar", help="baixa um arquivo do bucket")
    p_baixar.add_argument("nome", help="nome do arquivo no bucket")
    p_baixar.add_argument(
        "destino",
        nargs="?",
        default=None,
        help="onde salvar no computador (opcional)",
    )

    p_apagar = sub.add_parser("apagar", help="apaga um arquivo do bucket")
    p_apagar.add_argument("nome", help="nome do arquivo no bucket")

    return parser


def main(argv=None):
    args = criar_parser().parse_args(argv)

    # Escolhe o modo: demo (pasta local) ou real (S3 com boto3).
    if args.demo:
        armazenamento = ArmazenamentoDemo()
        print("[modo demo] usando a pasta local demo_bucket/ como bucket")
    else:
        try:
            armazenamento = ArmazenamentoS3(args.bucket)
        except (ValueError, RuntimeError) as erro:
            print(f"Erro: {erro}")
            return 1
        print(f"[modo real] bucket: {args.bucket}")

    try:
        if args.comando == "upload":
            nome = armazenamento.upload(args.arquivo)
            print(f"Upload concluído: {nome}")

        elif args.comando == "listar":
            arquivos = armazenamento.listar()
            if not arquivos:
                print("O bucket está vazio.")
            else:
                print(f"{len(arquivos)} arquivo(s) no bucket:")
                for arquivo in arquivos:
                    print(f"  - {arquivo['nome']} ({arquivo['tamanho']} bytes)")

        elif args.comando == "baixar":
            destino = armazenamento.baixar(args.nome, args.destino)
            print(f"Download concluído: {destino}")

        elif args.comando == "apagar":
            nome = armazenamento.apagar(args.nome)
            print(f"Arquivo apagado: {nome}")

    except ErroArquivoNaoEncontrado as erro:
        print(f"Erro: {erro}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Exemplo de função AWS Lambda — projeto de estudo.

O que é o Lambda?
    É o serviço da AWS que roda um pedaço de código seu quando algo
    acontece, sem você precisar manter um servidor ligado. Você só
    paga pelo tempo que a função roda (e o Free Tier inclui muitas
    execuções gratuitas por mês).

O que esta função faz:
    Quando um arquivo novo é enviado para o bucket S3, a AWS chama
    esta função automaticamente (isso se chama "trigger" ou gatilho).
    A função lê o evento, descobre o nome e o tamanho do arquivo e
    registra essas informações no log (CloudWatch Logs).

Como testar sem AWS:
    Rode este arquivo direto no computador:
        python3 lambda_function.py
    Ele usa um evento de exemplo, igualzinho ao que o S3 enviaria.

Como publicar na AWS de verdade:
    O passo a passo completo está no README.md, na seção
    "Bônus: a função Lambda".
"""

import json
import urllib.parse


def lambda_handler(event, context):
    """
    Ponto de entrada da função Lambda.

    Parâmetros:
        event   -> dicionário com os dados do que aconteceu
                   (no nosso caso: um arquivo novo no bucket S3)
        context -> informações da execução (tempo restante etc.).
                   Neste exemplo simples, não precisamos dele.

    Retorna um dicionário com statusCode e uma mensagem,
    no formato que a AWS espera.
    """
    resultados = []

    # O evento do S3 traz uma lista chamada "Records".
    # Cada item é um arquivo que foi enviado.
    for registro in event.get("Records", []):
        # Nome do bucket de onde veio o arquivo.
        bucket = registro["s3"]["bucket"]["name"]

        # Nome do arquivo (a "chave" do objeto).
        # O S3 envia o nome codificado para URL (espaço vira "+"),
        # por isso usamos unquote_plus para voltar ao nome original.
        nome_arquivo = urllib.parse.unquote_plus(
            registro["s3"]["object"]["key"]
        )

        # Tamanho do arquivo em bytes.
        tamanho = registro["s3"]["object"].get("size", 0)

        # print() dentro do Lambda vai para o CloudWatch Logs,
        # que é onde você lê os registros da função no console da AWS.
        print(
            f"Novo arquivo no bucket '{bucket}': "
            f"{nome_arquivo} ({tamanho} bytes)"
        )

        resultados.append(
            {"bucket": bucket, "arquivo": nome_arquivo, "tamanho": tamanho}
        )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {"arquivos_processados": resultados}, ensure_ascii=False
        ),
    }


# ---------------------------------------------------------------------------
# Teste local: evento de exemplo igual ao que o S3 enviaria
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    evento_exemplo = {
        "Records": [
            {
                "s3": {
                    "bucket": {"name": "meu-bucket-de-estudo"},
                    "object": {"key": "notas.txt", "size": 128},
                }
            }
        ]
    }

    resposta = lambda_handler(evento_exemplo, None)
    print("Resposta da função:")
    print(resposta["body"])

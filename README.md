# Gerenciador de arquivos no Amazon S3 — projeto básico de AWS

Um programa em Python, feito para quem está começando em AWS, que faz
**upload, lista, baixa e apaga arquivos de um bucket do Amazon S3**
usando a biblioteca oficial **boto3**.

> **Transparência:** este é um **projeto de estudo**, feito para aprender
> os conceitos básicos de AWS (S3, IAM e Lambda). Não é um sistema de
> produção e não representa experiência profissional com AWS.

## O que você aprende aqui

| Conceito | O que é, em uma frase |
|---|---|
| **Bucket** | Um "balde" no S3 onde os arquivos ficam guardados. O nome do bucket é único no mundo inteiro. |
| **Objeto** | Cada arquivo guardado no bucket, identificado por um nome (a "chave"). |
| **IAM** | O serviço que controla **quem** pode fazer **o quê** na sua conta AWS (usuários e permissões). |
| **Lambda** | Código que roda automaticamente quando algo acontece (ex.: um arquivo novo no bucket), sem servidor ligado. |
| **boto3** | A biblioteca oficial da AWS para Python — é como seu código conversa com a AWS. |

Esses são exatamente os conceitos que aparecem nas vagas júnior que pedem
"noções de AWS": saber o que é um bucket, criar um usuário com permissão
mínima, usar o boto3 e entender o que uma função Lambda faz.

## Comece sem conta AWS: o modo demo

Você **não precisa de conta na AWS** para rodar este projeto. No modo
demo, o programa simula o S3 com uma pasta local chamada `demo_bucket/`:

```bash
# 1. Crie um arquivo qualquer para testar
echo "Olá, AWS!" > notas.txt

# 2. Envie para o "bucket" simulado
python3 app.py --demo upload notas.txt

# 3. Veja o que tem no bucket
python3 app.py --demo listar

# 4. Baixe de volta
python3 app.py --demo baixar notas.txt

# 5. Apague do bucket
python3 app.py --demo apagar notas.txt
```

Rode também os testes automatizados (só modo demo, sem internet):

```bash
python3 testes.py
```

E o exemplo da função Lambda, com um evento de exemplo:

```bash
python3 lambda_function.py
```

## Modo real: usando o Amazon S3 de verdade

Quando estiver confortável com o demo, siga este passo a passo.
Ele usa o **Free Tier** (nível gratuito) da AWS.

### 1. Crie a conta gratuita na AWS

1. Acesse [aws.amazon.com](https://aws.amazon.com) e clique em
   "Criar uma conta da AWS".
2. Informe e-mail, senha e dados pessoais. A AWS pede um cartão de
   crédito para validar a identidade, mesmo no nível gratuito.
3. Escolha o plano de suporte **Basic (gratuito)**.
4. Ao terminar, você entra no **Console da AWS** com o usuário **root**
   (o dono da conta). Use o root **só** para o próximo passo.

### 2. Crie um usuário IAM só para este projeto (nunca use o root no dia a dia)

O usuário root pode fazer **tudo** na conta, inclusive apagar tudo e
gerar cobranças. Por segurança, o código deve usar um usuário comum,
com **somente** a permissão necessária — isso se chama
**princípio do menor privilégio**.

1. No console, busque por **IAM** e abra o serviço.
2. Vá em **Usuários → Criar usuário**. Nome sugerido: `estudo-s3`.
3. **Não** marque acesso ao console; queremos só **acesso programático**
   (chaves para o código usar).
4. Em permissões, escolha **Anexar políticas diretamente** e marque
   apenas **`AmazonS3FullAccess`**. Para um estudo, isso basta — em
   produção, o ideal é restringir ainda mais, só ao bucket do projeto.
5. Conclua a criação, abra o usuário e vá em
   **Credenciais de segurança → Criar chave de acesso**.
6. Escolha o uso "Código em execução fora da AWS" e copie o
   **Access Key ID** e a **Secret Access Key**.
   A secret só aparece **uma vez** — guarde num lugar seguro.
   **Nunca** coloque essas chaves no código nem as envie para o GitHub.

### 3. Crie o bucket

1. No console, busque por **S3** e abra o serviço.
2. Clique em **Criar bucket**.
3. Dê um nome único no mundo, só com letras minúsculas, números e
   hífens. Ex.: `tiago-estudo-s3-2026` (se já existir, invente outro).
4. Região: escolha **América do Sul (São Paulo) — sa-east-1**,
   a mais perto do Brasil.
5. Deixe o restante no padrão (principalmente **"Bloquear todo o
   acesso público" ligado**) e clique em **Criar bucket**.

### 4. Configure as credenciais no seu computador

Instale a biblioteca do projeto:

```bash
pip install -r requirements.txt
```

Depois configure as credenciais de **uma** destas formas
(o boto3 encontra sozinho, você não escreve chave no código):

**Opção A — AWS CLI (recomendada):**

```bash
# Instale o AWS CLI seguindo a documentação oficial da AWS, depois:
aws configure
# Ele pergunta: Access Key ID, Secret Access Key,
# região padrão (sa-east-1) e formato de saída (json).
# As chaves ficam guardadas em ~/.aws/credentials, fora do projeto.
```

**Opção B — variáveis de ambiente:**

```bash
export AWS_ACCESS_KEY_ID="sua-access-key"
export AWS_SECRET_ACCESS_KEY="sua-secret-key"
export AWS_DEFAULT_REGION="sa-east-1"
```

### 5. Rode no modo real

```bash
# Informe o bucket com --bucket...
python3 app.py --bucket tiago-estudo-s3-2026 upload notas.txt
python3 app.py --bucket tiago-estudo-s3-2026 listar
python3 app.py --bucket tiago-estudo-s3-2026 baixar notas.txt
python3 app.py --bucket tiago-estudo-s3-2026 apagar notas.txt

# ...ou guarde o nome numa variável de ambiente:
export AWS_S3_BUCKET="tiago-estudo-s3-2026"
python3 app.py listar
```

Confira no console do S3: o arquivo aparece (e some) no bucket de verdade.

## Bônus: a função Lambda

O arquivo `lambda_function.py` é uma função que **reage sozinha**
quando um arquivo novo chega ao bucket, registrando nome e tamanho
no log. Para publicar na AWS:

1. No console, busque por **Lambda** → **Criar função**.
2. Escolha "Criar do zero", nome `registra-arquivo-novo`,
   runtime **Python 3.12** (ou a versão mais recente disponível).
3. Apague o código de exemplo e cole o conteúdo de `lambda_function.py`.
   Clique em **Deploy**.
4. Na função, clique em **Adicionar gatilho** (Add trigger) →
   escolha **S3** → selecione seu bucket → tipo de evento
   **Todos os eventos de criação de objeto** (All object create events).
5. Faça upload de um arquivo com o `app.py` e depois abra a aba
   **Monitorar → Logs** da função: você verá a linha
   "Novo arquivo no bucket ..." registrada.

Isso é a base de muita automação em nuvem: **um evento dispara um código**.

## ⚠️ Custos: leia antes de usar o modo real

- O **Free Tier** da AWS tem **limites** (por exemplo, uma quantidade de
  armazenamento e de requisições gratuitas por mês no S3, e um número de
  execuções gratuitas no Lambda). Para este projeto de estudo, com
  arquivos pequenos, o uso normal fica dentro do gratuito.
- Mesmo assim, **crie um alerta de cobrança** logo ao abrir a conta:
  no console, **Billing → Budgets → Criar orçamento**, com um valor
  baixo (ex.: US$ 1). Assim você é avisado por e-mail se algo gerar custo.
- **Apague os recursos depois de estudar**: esvazie e exclua o bucket,
  exclua a função Lambda e desative/apague a chave de acesso do usuário
  IAM. Recurso esquecido é a causa mais comum de cobrança surpresa.
- **Nunca** compartilhe suas chaves de acesso nem as coloque no GitHub.
  Se uma chave vazar, apague-a imediatamente no IAM e crie outra.

## Estrutura do projeto

```
projeto-aws-basico/
├── app.py              # CLI: upload, listar, baixar, apagar (demo e real)
├── lambda_function.py  # Exemplo de função Lambda que reage ao bucket
├── testes.py           # Testes automatizados (só modo demo, sem rede)
├── requirements.txt    # boto3 (só necessário no modo real)
├── .gitignore          # Ignora .env, __pycache__, demo_bucket/ etc.
└── README.md           # Este arquivo
```

## Próximos passos para continuar aprendendo

1. Listar só arquivos de uma "pasta" do bucket (prefixo).
2. Gerar um link temporário de download (URL pré-assinada).
3. Fazer a Lambda salvar um registro num banco DynamoDB.
4. Estudar para a certificação **AWS Cloud Practitioner**, a de entrada.

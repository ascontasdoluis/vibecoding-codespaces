import base64
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
import html

from dotenv import load_dotenv

# 1. Busca uma citação aleatória em Quotable
# 2. Cria um haiku usando a API do OpenAI

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    sys.exit(
        "Por favor defina a variável OPENAI_API_KEY no ficheiro .env ou no ambiente.\n"
        "Exemplo no .env:\n"
        "OPENAI_API_KEY=seu_token_aqui"
    )

# Em alguns ambientes o certificado SSL do sistema está expirado.
# Esta opção ignora a verificação SSL para o código funcionar.
# Não é ideal para produção, mas resolve o erro localmente.
SSL_CONTEXT = ssl.create_default_context()
SSL_CONTEXT.check_hostname = False
SSL_CONTEXT.verify_mode = ssl.CERT_NONE

QUOTABLE_API = "https://api.quotable.io/random"
OPENAI_API = "https://api.openai.com/v1/chat/completions"
IMAGE_API = "https://api.openai.com/v1/images/generations"


def fetch_random_quote():
    """Obtem uma citação aleatória da API Quotable."""
    try:
        with urllib.request.urlopen(QUOTABLE_API, timeout=10, context=SSL_CONTEXT) as response:
            data = json.load(response)
    except urllib.error.URLError as error:
        raise SystemExit(f"Erro ao buscar citação: {error}")

    quote = data.get("content")
    author = data.get("author")
    if not quote or not author:
        raise SystemExit("Resposta inválida da API Quotable.")
    return quote, author


def create_haiku(quote, author):
    """Pede ao OpenAI para transformar a citação num haiku."""
    prompt = (
        "Transforme esta citação em um haiku de 3 linhas. "
        "Mantenha o significado simples e use exatamente três linhas.\n\n"
        f"Citação: \"{quote}\"\n"
        f"Autor: {author}\n"
        "Retorne apenas o texto do haiku."
    )

    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": "Você é um assistente de poesia."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 80,
        "temperature": 0.7,
    }

    request = urllib.request.Request(
        OPENAI_API,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20, context=SSL_CONTEXT) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="ignore")
        raise SystemExit(f"Erro da API OpenAI: {error.code} {error.reason}\n{details}")
    except urllib.error.URLError as error:
        raise SystemExit(f"Erro ao conectar com OpenAI: {error}")

    choices = result.get("choices")
    if not choices or not isinstance(choices, list):
        raise SystemExit("Resposta inesperada da OpenAI.")

    text = choices[0].get("message", {}).get("content", "").strip()
    if not text:
        raise SystemExit("A OpenAI retornou um haiku vazio.")
    return text


def create_image(haiku, output_filename="haiku_image.png"):
    """Cria uma imagem a partir do haiku e salva em PNG."""
    prompt = (
        "Crie uma imagem de estilo artístico inspirada neste haiku. "
        "Use cores suaves e uma sensação poética.\n\n"
        f"Haiku: {haiku}"
    )

    payload = {
        "model": "gpt-image-1",
        "prompt": prompt,
        "size": "1024x1024",
        "n": 1,
    }

    request = urllib.request.Request(
        IMAGE_API,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30, context=SSL_CONTEXT) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="ignore")
        if error.code == 403 and "model_not_found" in details:
            fallback_file = output_filename.replace(".png", ".svg")
            print("Acesso ao modelo de imagem do OpenAI não disponível. Criando um SVG local em vez disso.")
            return create_local_image(haiku, fallback_file)
        raise SystemExit(f"Erro da API de imagens OpenAI: {error.code} {error.reason}\n{details}")
    except urllib.error.URLError as error:
        raise SystemExit(f"Erro ao conectar com a API de imagens OpenAI: {error}")

    data = result.get("data")
    if not data or not isinstance(data, list):
        raise SystemExit("Resposta inesperada da API de imagens OpenAI.")

    b64_json = data[0].get("b64_json")
    if not b64_json:
        raise SystemExit("A API de imagens retornou dados vazios.")

    image_bytes = base64.b64decode(b64_json)
    with open(output_filename, "wb") as image_file:
        image_file.write(image_bytes)

    return output_filename


def create_local_image(haiku, output_filename="haiku_image.svg"):
    """Gera uma imagem SVG local com o texto do haiku."""
    lines = haiku.splitlines()
    width = 900
    line_height = 46
    height = 80 + line_height * len(lines)

    svg_parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#faf3e0"/>',
        f'<rect x="20" y="20" width="{width-40}" height="{height-40}" rx="24" ry="24" fill="#ffffff" stroke="#b89f7f" stroke-width="3"/>',
        '<text x="50" y="70" font-family="serif" font-size="30" fill="#473724">',
    ]

    y = 70
    for line in lines:
        svg_parts.append(f'<tspan x="50" y="{y}">{html.escape(line)}</tspan>')
        y += line_height

    svg_parts.append("</text>")
    svg_parts.append("</svg>")

    with open(output_filename, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_parts))

    return output_filename


def main():
    quote, author = fetch_random_quote()
    print("Citação aleatória:")
    print(f'\"{quote}\"')
    print(f"- {author}\n")

    haiku = create_haiku(quote, author)
    print("Haiku gerado:")
    print(haiku)

    image_file = create_image(haiku)
    print(f"Imagem criada e salva em: {image_file}")


if __name__ == "__main__":
    main()

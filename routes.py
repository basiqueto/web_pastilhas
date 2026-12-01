import requests
from dotenv import load_dotenv
import os

from flask import session

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL")


def get_headers():
    """Gera o cabeçalho padrão com o Token JWT, se existir na sessão."""
    token = session.get('access_token')
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def api_post(endpoint, payload):
    """
        Metodo genérico para requisições POST para a API.
    """
    url = f"{API_BASE_URL}{endpoint}"

    try:
        # timeout=10: Se a API não responder em 10 segundos, cancela!
        resposta = requests.post(url, json=payload, headers=get_headers(), timeout=5)
        print(f"rota:{endpoint} - status_code:{resposta}")
        return resposta
    # Captura QUALQUER erro de rede (Sem internet, API caiu, Timeout)
    except requests.exceptions.RequestException as e:
        print(f"Erro de comunicação com a API [POST {endpoint}]: {e}")
        return None  # Retorna Nulo de forma silenciosa para o app.py tratar


def api_get(endpoint):
    url = f"{API_BASE_URL}{endpoint}"
    try:
        return requests.get(url, headers=get_headers(), timeout=2)
    except requests.exceptions.RequestException as e:
        print(f"Erro de comunicação com a API [GET {endpoint}]:{e}")
        return None


def get_pastilha():
    return api_get("/listar_pastilha")


def get_fabricante():
    return api_get("/listar_fabricante")


def get_fornecedor():
    return api_get("/listar_fornecedor")


def get_funcionario():
    return api_get("/listar_funcionario")


def get_movimentacao():
    return api_get("/listar_movimentacao")


def post_pastilha(tipo_aplicacao, cor, material, fornecedor_id):

    dados = {
        "tipo_aplicacao": tipo_aplicacao,
        "cor": cor,
        "material": material,
        "fornecedor_id": fornecedor_id
    }

    return api_post("/cadastro_pastilha", dados)


def post_fabricante(nome, cnpj):

    dados = {
        "nome": nome,
        "cnpj": cnpj
    }

    return api_post("/cadastro_fabricante", dados)


def post_fornecedor(nome, cnpj, email):

    dados = {
        "nome": nome,
        "email": email,
        "cnpj": cnpj,
    }

    return api_post("/cadastro_fornecedor", dados)


def post_funcionario(nome, email, senha):

    dados = {
        "nome": nome,
        "email": email,
        "senha": senha
    }

    return api_post("/cadastro_funcionario", dados)


def post_movimentacao(quantidade, pastilha_id, tipo):

    dados = {
        "quantidade": quantidade,
        "pastilha_id": pastilha_id,
        "tipo": tipo
    }

    return api_post("/cadastro_movimentacao", dados)
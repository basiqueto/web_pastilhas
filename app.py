import requests
from flask import request, render_template, session, redirect, url_for, flash, Flask, g
from routes import post_fabricante, post_fornecedor, post_pastilha, post_funcionario, get_pastilha, get_fornecedor, \
    get_fabricante, post_movimentacao, get_movimentacao, API_BASE_URL, api_post
import jwt
from dotenv import load_dotenv
import os
from functools import wraps

load_dotenv()

API_BASE_URL = os.getenv('API_BASE_URL')

app = Flask(__name__)
# mover para .env
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY')


def login_required(f):
    """
       Decorador para proteger rotas da Aplicação Web.
       Verifica se o token JWT existe na sessão.
       """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('access_token'):
            flash("Você precisa estar logado para acessar!", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)

    return decorated_function


def role_required(papel_exigido):
    """
       Fábrica de decoradores para RBAC (Controle de Acesso).
       Verifica se o usuário está logado e se possui o papel exato exigido.

       Args:
           papel_exigido (str): O papel necessário para acessar a rota (ex: 'admin').
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 1. Verifica se está logado (Temos o Token?)
            token = session.get('access_token')
            if not token:
                flash(' Você precisa estar logado para acessar!', 'danger')
                return redirect(url_for('login'))
            try:
                # 2. Decodifica o Crachá (Lemos a Claim sem precisar da chave secreta)
                # verify_signature=False porque a validação real de segurança
                # acontece lá na API quando formos salvar/buscar dados.
                payload = jwt.decode(token, options={"verify_signature": False})

                # 3. Verifica a Permissão (Ele é quem diz ser?)
                if payload.get("papel") != papel_exigido:
                    flash(f'Acesso negado: Requer privilégios de {papel_exigido}!', 'danger', )
                    # Redireciona para uma rota segura (ex: dashboard ou home)
                    return redirect(url_for('principal'))
            except Exception as e:
                # Se o token for inválido, quebrado ou corrompido
                session.clear()
                print(f'Erro ao decodificar token: {e}')
                flash('Sessão inválida. Por favor, faça login novamente.', 'danger')
                return redirect(url_for('login'))
            return f(*args, **kwargs)

        return decorated_function

    return decorator


@app.before_request
def carregar_usuario_logado():
    """
        Executa antes de cada requisição.
        Pega o token da sessão, decodifica a payload e salva no objeto 'g' do Flask.
        """
    token = session.get('access_token')
    if token:
        try:
            # Decodifica as Claims do token sem precisar da chave secreta
            # (pois o token já foi validado pela API, aqui queremos só ler o payload)
            payload = jwt.decode(token, options={"verify_signature": False})
            g.current_user = {
                "papel": payload.get("papel"),
                "nome": payload.get("nome"),
                "id": payload.get("sub")
            }
        except Exception as e:
            print(f"Erro ao decodificar token: {e}")
            g.current_user = None
    else:
        g.current_user = None


@app.context_processor
def injetar_current_user():
    print("log: injetar_current_user:", g.current_user)
    return dict(current_user=g.current_user)


@app.route('/')
def home():
    return render_template("home.html")


@app.route('/dashboard')
@login_required
def dashboard():
    pastilhas_resultado = get_pastilha().json()
    fabricantes_resultado = get_fabricante().json()
    fornecedores_resultado = get_fornecedor().json()
    movimentacoes = get_movimentacao().json()
    print(movimentacoes)
    return render_template("dashboard.html", qtd_pastilhas=len(pastilhas_resultado["pastilha"]),
                           qtd_fabricantes=len(fabricantes_resultado["fabricante"]),
                           qtd_fornecedores=len(fornecedores_resultado["fornecedor"]),
                           movimentacoes=movimentacoes["movimento"])


@app.route('/funcionarios', methods=['GET', 'POST'])
def funcionarios():
    if request.method == 'POST':
        nome = request.form.get('form-nome')
        email = request.form.get('form-email')
        senha = request.form.get('form-senha')
        print("jhg", nome, email, senha)

        if not nome or not email or not senha:
            print('Valores não encontrados')
            flash(f'Preencha todos os campos', 'danger')
            return redirect(url_for('funcionarios'))
        try:
            print("Cadastrando funcionario...")
            novo_func = post_funcionario(nome=nome, email=email, senha=senha)
            if novo_func.status_code == 201:
                flash(f'Cadastro realizado com sucesso!', 'success')
                return redirect(url_for('login'))
            else:
                flash(f'Erro ao cadastrar!', 'error')
                return redirect(url_for('login'))


        except Exception as e:
            print(f'ERROR: {e}')
            redirect(url_for('login'))

    return render_template("login.html")


@app.route('/pastilhas', methods=['GET', 'POST'])
def pastilhas():
    if request.method == 'POST':
        tipo_aplicacao = request.form.get('form-tipo_aplicacao')
        material = request.form.get('form-material')
        cor = request.form.get('form-cor')
        fornecedor_id = request.form.get('form-fornecedor_id')

        print('ads', tipo_aplicacao)
        print('ads', material)
        print('ads', cor)
        print('ads', fornecedor_id)

        if not tipo_aplicacao or not material or not cor:
            print('Valores não encontrados')
            flash(f'Preencha todos os campos', 'error')
            return redirect(url_for('pastilhas'))
        try:
            print("Cadastrando empresa...")
            nova_pastilha = post_pastilha(tipo_aplicacao=tipo_aplicacao, material=material, cor=cor, fornecedor_id=int(fornecedor_id))
            if nova_pastilha.status_code == 201:
                flash(f'Cadastro realizado com sucesso!', 'success')
                return redirect(url_for('pastilhas'))
            if nova_pastilha.status_code == 403:
                flash(f'Acesso negado! Você não tem permissão para executar esta ação', 'error')
                return redirect(url_for('pastilhas'))
            if nova_pastilha.status_code == 500:
                flash('Erro ao cadastrar!', 'error')
                return redirect(url_for('pastilhas'))

        except Exception as e:
            print(f'ERROR: {e}')
            return redirect(url_for('pastilhas'))

    pastilhas_resultado = (get_pastilha()).json()
    print("22:", pastilhas_resultado)
    fornecedores_resultado = get_fornecedor().json()
    print("foi", pastilhas_resultado)
    return render_template("pastilhas.html", listar_pastilha=pastilhas_resultado["pastilha"],
                           fornecedores=fornecedores_resultado["fornecedor"])


@app.route('/fornecedores', methods=['GET', 'POST'])
def fornecedores():
    if request.method == 'POST':
        nome = request.form.get('form-nome')
        email = request.form.get('form-email')
        cnpj = request.form.get('form-cnpj')

        if not nome or not cnpj or not email:
            print('Valores não encontrados')
            flash(f'Preencha todos os campos', 'error')
            return redirect(url_for('fornecedores'))
        try:
            print("Cadastrando empresa...")
            novo_fornecedor = post_fornecedor(nome=nome, email=email, cnpj=cnpj)
            if novo_fornecedor.status_code == 201:
                flash(f'Cadastro realizado com sucesso!', 'success')
                return redirect(url_for('fornecedores'))
            if novo_fornecedor.status_code == 403:
                flash(f'Acesso negado! Você não tem permissão para executar esta ação', 'error')
                return redirect(url_for('fornecedores'))
            if novo_fornecedor.status_code == 500:
                flash('Erro ao cadastrar!', 'error')
                return redirect(url_for('fornecedores'))


        except Exception as e:
            print(f'ERROR: {e}')
            redirect(url_for('fornecedores'))

    fornecedores_resultado = get_fornecedor().json()
    print("foi", fornecedores_resultado)

    return render_template("cadastro_forn.html", listar_fornecedor=fornecedores_resultado["fornecedor"])


@app.route('/fabricantes', methods=['GET', 'POST'])
def fabricantes():
    if request.method == 'POST':
        empresa = request.form.get('form-empresa')
        cnpj = request.form.get('form-cnpj')

        if not empresa or not cnpj:
            print('Valores não encontrados')
            flash(f'Preencha todos os campos', 'error')
            return redirect(url_for('fabricantes'))
        try:
            print("Cadastrando empresa...")
            novo_fabricante = post_fabricante(nome=empresa, cnpj=cnpj)
            if novo_fabricante.status_code == 201:
                flash(f'Cadastro realizado com sucesso!', 'success')
                return redirect(url_for('fabricantes'))
            if novo_fabricante.status_code == 403:
                flash(f'Acesso negado! Você não tem permissão para executar esta ação', 'error')
                return redirect(url_for('fabricantes'))
            if novo_fabricante.status_code == 500:
                flash('Erro ao cadastrar!', 'error')
                return redirect(url_for('fabricantes'))

        except Exception as e:
            print(f'ERROR: {e}')
            redirect(url_for('fabricantes'))

    fabricantes_resultado = get_fabricante().json()
    print("foi", fabricantes_resultado)
    return render_template("cadastro_fabr.html", listar_fabricante=fabricantes_resultado["fabricante"])


@app.route('/movimentacoes', methods=['GET', 'POST'])
def listar_movimentacoes():
    if request.method == 'POST':
        quantidade = request.form.get('form-quantidade')
        pastilha_id = request.form.get('form-pastilha_id')
        tipo = request.form.get('form-tipo')

        if not quantidade or not pastilha_id or not tipo:
            print('Valores não encontrados')
            flash(f'Preencha todos os campos', 'error')
            return redirect(url_for('dashboard'))
        try:
            print("Cadastrando empresa...")
            nova_movimentacao = post_movimentacao(quantidade=quantidade, pastilha_id=pastilha_id, tipo=tipo)
            if nova_movimentacao.status_code == 201:
                flash(f'Cadastro realizado com sucesso!', 'success')
                return redirect(url_for('dashboard'))
            if nova_movimentacao.status_code == 403:
                flash(f'Acesso negado! Você não tem permissão para executar esta ação', 'error')
                return redirect(url_for('dashboard'))
            if nova_movimentacao.status_code == 500:
                flash('Erro ao cadastrar!', 'error')
                return redirect(url_for('dashboard'))

        except Exception as e:
            print(f'ERROR: {e}')
            redirect(url_for('dashboard'))

    movimentacoes_resultado = get_movimentacao()

    print("movimenta", movimentacoes_resultado)
    return render_template("dashboard.html", listar_movimentacao=movimentacoes_resultado["movimentacao"])


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Tela de Login da Aplicação Web."""
    if request.method == 'GET':
        return render_template('login.html')

    # Pega os dados do formulário HTML
    email = request.form.get('form-email')
    password = request.form.get('form-senha')

    # 1. Faz a chamada POST para a nossa API RESTful
    rota = f"/login"
    payload = {"email": email, "senha": password}

    try:
        response = api_post(rota, payload)
        if response is None:
            flash("O servidor está demorando para responder. Tente novamente mais tarde.", "danger")
            return render_template('login.html')
        data = response.json()
        if response.status_code == 200:
            # 2. SEGURANÇA EXTREMA: Guarda o token na sessão criptografada do Flask Web
            # A sessão do Flask gera um cookie HttpOnly automaticamente no navegador.
            session['access_token'] = data.get('access_token')
            return redirect(url_for('dashboard'))

        msg = data.get('msg', 'Credenciais inválidas.')
        flash(msg, "danger")
        return render_template('login.html')

    except requests.exceptions.RequestException as e:
        flash("Erro ao conectar a API.", "danger")
        print('log: login_erro:', e)
        return render_template('login.html')


@app.route('/logout')
def logout():
    """Remove o token da sessão do usuário e desloga."""
    session.clear()
    flash("Você saiu da sua conta.", "success")
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True, port=5005, host="0.0.0.0")

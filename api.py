# api.py — Servidor de Licenças GRATUITO (Flask + SQLite)
from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime, timedelta
import hashlib

app = Flask(__name__)

# === BANCO DE DADOS (CRIA AUTOMATICAMENTE) ===
def init_db():
    conn = sqlite3.connect('licencas.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS usuarios (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 nome TEXT NOT NULL,
                 chave TEXT NOT NULL UNIQUE,
                 data_criacao TEXT,
                 expira_em TEXT)''')
    conn.commit()
    conn.close()

init_db()  # Cria o banco na primeira execução

# === GERA CHAVE ÚNICA ===
def gerar_chave(nome):
    return hashlib.sha256(f"{nome}{datetime.now().timestamp()}".encode()).hexdigest()[:16]

# === ROTA: ATIVAR (primeira vez) ===
@app.route('/ativar', methods=['POST'])
def ativar():
    try:
        data = request.get_json()
        nome = data.get('nome', '').strip()
        chave = data.get('chave', '').strip()

        if not nome or not chave:
            return jsonify({'status': 'erro', 'msg': 'Nome e chave obrigatórios'}), 400

        conn = sqlite3.connect('licencas.db')
        c = conn.cursor()

        # Verifica se já existe
        c.execute("SELECT * FROM usuarios WHERE nome=? AND chave=?", (nome, chave))
        user = c.fetchone()

        if user:
            expira = datetime.fromisoformat(user[4])
            if datetime.now() > expira:
                conn.close()
                return jsonify({'status': 'erro', 'msg': 'Licença expirada'}), 403
            conn.close()
            return jsonify({'status': 'ok', 'msg': 'Já ativado', 'expira': expira.isoformat()})

        # Nova ativação
        nova_chave = gerar_chave(nome)
        expira = datetime.now() + timedelta(days=365)  # 1 ano
        c.execute("""INSERT INTO usuarios (nome, chave, data_criacao, expira_em)
                     VALUES (?, ?, ?, ?)""",
                  (nome, nova_chave, datetime.now().isoformat(), expira.isoformat()))
        conn.commit()
        conn.close()

        return jsonify({
            'status': 'ok',
            'msg': 'Ativado com sucesso!',
            'chave_gerada': nova_chave,
            'expira_em': expira.isoformat()
        })

    except Exception as e:
        return jsonify({'status': 'erro', 'msg': str(e)}), 500

# === ROTA: VALIDAR (app checa) ===
@app.route('/validar', methods=['POST'])
def validar():
    try:
        data = request.get_json()
        nome = data.get('nome')
        chave = data.get('chave')

        conn = sqlite3.connect('licencas.db')
        c = conn.cursor()
        c.execute("SELECT expira_em FROM usuarios WHERE nome=? AND chave=?", (nome, chave))
        result = c.fetchone()
        conn.close()

        if result and datetime.now() < datetime.fromisoformat(result[0]):
            return jsonify({'status': 'valid', 'expira': result[0]})
        else:
            return jsonify({'status': 'invalid'}), 401
    except:
        return jsonify({'status': 'invalid'}), 401

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
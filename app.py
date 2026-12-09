import os
import requests
from flask import Flask, request

app = Flask(__name__)

# =====================================================================
# 1. CONFIGURACOES DA LOJA POP MODAS
# =====================================================================
API_KEY = os.environ.get("GEMINI_API_KEY", "COLE_SUA_CHAVE_AQUI")

# Link CSV da sua Planilha do Google (Leitura em tempo real)
LINK_PLANILHA_CSV = "https://google.com"

CONFIG_LOJA = {
    "nome": "Loja Pop Modas",
    "localizacao": "Zona Norte de Panambi/RS — bem em frente a loja de carros Torquetti, descendo ao lado direito da Escola Estadual de Ensino Medio Jose de Anchieta.",
    "horario": "Segunda a Sabado, das 09h as 19h",
    "entrega": "Entregamos em toda Panambi (taxa fixa de R$ 10,00) ou retirada gratis direto na loja.",
    "pagamento": "Aceitamos Pix, cartao de credito/debito e dinheiro.",
    "descontos": "10% de desconto nas compras acima de R$ 300,00 (e +5% extra pagando no Pix)."
}

ESTOQUE_RESERVA = """
Categoria,Produto,Tamanhos,Preco,Estoque,Promocao
Infantil,Camiseta Infantil,4 ao 10,R$ 29.90,5 unidades,Sim - 20% OFF
Calcas,Calca Jeans Masculina/Feminina,36 ao 46,R$ 89.90,Disponivel,Nao
Cuecas,Kit 3 Cuecas Boxer Algodao,P M G GG,R$ 45.00,Disponivel,Promocao
"""

# =====================================================================
# 2. BUSCA ESTOQUE E PROMOCOES EM TEMPO REAL (Google Sheets)
# =====================================================================
def obter_catalogo_tempo_real():
    try:
        resp = requests.get(LINK_PLANILHA_CSV, timeout=5)
        resp.encoding = 'utf-8'
        if resp.status_code == 200 and resp.text.strip():
            return resp.text
    except Exception as e:
        print("Erro ao ler planilha:", e)
    return ESTOQUE_RESERVA

# =====================================================================
# 3. INTELIGENCIA ARTIFICIAL GENERATIVA (GEMINI)
# =====================================================================
def perguntar_ia(mensagem_cliente):
    url = "https://googleapis.com"
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": API_KEY
    }

    tabela_atual = obter_catalogo_tempo_real()

    instrucao_sistema = f"""
Voce e o(a) atendente virtual oficial da {CONFIG_LOJA['nome']}, uma loja de roupas acolhedora, simpatica e prestativa localizada na {CONFIG_LOJA['localizacao']}.

SUAS REGRAS DE ATENDIMENTO:
1. Responda TODAS as mensagens de forma natural, humana, educada e persuasiva, como um excelente vendedor de loja no WhatsApp (use emojis com moderacao).
2. Sempre que o cliente perguntar sobre roupas, tamanhos, precos, calcas, cuecas, camiseta infantil ou promocoes, consulte a TABELA DE ESTOQUE EM TEMPO REAL abaixo e informe exatamente o que esta disponivel e o que esta em promocao.
3. Se um item estiver marcado como Esgotado ou 0 unidades, avise com educacao e sugira outra peca parecida que esteja disponivel.
4. Se o cliente pedir a chave Pix, informe que um atendente humano ja vai enviar o codigo/QR Code para finalizar o pagamento com seguranca, ou que ele pode pagar na entrega/retirada.
5. Mantenha as respostas curtas, claras e faceis de ler no celular.

INFORMACOES DA LOJA:
- Endereco: {CONFIG_LOJA['localizacao']}
- Horario: {CONFIG_LOJA['horario']}
- Entrega: {CONFIG_LOJA['entrega']}
- Pagamento: {CONFIG_LOJA['pagamento']}
- Promocoes Gerais: {CONFIG_LOJA['descontos']}

TABELA DE ESTOQUE E PROMOCOES EM TEMPO REAL (CSV):
{tabela_atual}
"""

    dados = {
        "systemInstruction": {
            "parts": [{"text": instrucao_sistema}]
        },
        "contents": [
            {
                "parts": [{"text": mensagem_cliente}]
            }
        ]
    }

    try:
        resposta = requests.post(url, headers=headers, json=dados, timeout=15)
        resultado = resposta.json()
        return resultado["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("Erro na IA:", e)
        return f"Ola! Bem-vindo(a) a {CONFIG_LOJA['nome']}! No momento estou atualizando nosso sistema de estoque, mas ja vou te responder. Estamos na Zona Norte de Panambi (em frente a Torquetti)!"

# =====================================================================
# 4. ROTA DO WHATSAPP (TWILIO WEBHOOK)
# =====================================================================
def escapar_xml(texto):
    return (texto.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;")
                 .replace('"', "&quot;")
                 .replace("'", "&apos;"))

@app.route("/whatsapp", methods=["POST"])
@app.route("/webhook", methods=["POST"])
@app.route("/", methods=["POST"])
def webhook_whatsapp():
    mensagem_cliente = request.values.get("Body", "").strip()
    if not mensagem_cliente:
        mensagem_cliente = "Ola"

    resposta_ia = perguntar_ia(mensagem_cliente)
    resposta_segura = escapar_xml(resposta_ia)

    xml_resposta = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{resposta_segura}</Message>
</Response>"""
    return xml_resposta, 200, {"Content-Type": "application/xml"}

@app.route("/", methods=["GET"])
def home():
    return "Bot da Loja Pop Modas (Panambi - Zona Norte) esta ONLINE 24/7!", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

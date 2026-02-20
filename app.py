import streamlit as st
import pdfplumber
import genanki
import pandas as pd
import re
import io
import random
from typing import List, Dict, Optional

# Configuração inicial da página e layout
st.set_page_config(
    page_title="FLASH GENERATOR",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Estilos CSS globais (Clean UI / Light Mode)
st.markdown("""
    <style>
    /* Reset e Fundo Geral */
    .stApp { background-color: #F8FAFC; color: #1E293B; font-family: 'Inter', sans-serif; }
    
    #MainMenu, header, footer {visibility: hidden;}
    [data-testid="stSidebar"] {display: none;}

    h1 { color: #111827; font-weight: 800; text-align: center; letter-spacing: -0.025em; margin-bottom: 2rem; }

    /* Estilização dos "Cards" (Containers brancos) */
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlock"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 2rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        margin-bottom: 1.5rem;
    }

    /* Botoes Azuis */
    .stButton>button {
        width: 100%; background-color: #3B82F6; color: white; border: none;
        border-radius: 10px; padding: 0.8rem 1.5rem; font-weight: 600; transition: all 0.2s ease;
    }
    .stButton>button:hover { background-color: #2563EB; box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3); }

    /* Area de Upload */
    [data-testid="stFileUploader"] { text-align: center; padding: 1rem; }
    [data-testid="stFileUploader"] label { color: #3B82F6; font-weight: 700; font-size: 1.2rem; display: none; }
    [data-testid="stFileUploader"] div[role="button"] { background-color: #EFF6FF; border: 2px dashed #BFDBFE; color: #3B82F6; }

    /* Tabela e Selectbox */
    .stDataEditor { border: 1px solid #E2E8F0; border-radius: 12px; background-color: #FFFFFF; }
    th { color: #3B82F6 !important; }
    .stSelectbox div[data-baseweb="select"] { background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

# Inicialização do estado da sessão (Singleton pattern simplificado)
if 'step' not in st.session_state:
    st.session_state.step = 'UPLOAD'
if 'data' not in st.session_state:
    st.session_state.data = []
if 'filename' not in st.session_state:
    st.session_state.filename = ""

def reset_view():
    """Reseta a aplicação para o estado inicial de upload."""
    st.session_state.step = 'UPLOAD'
    st.session_state.data = []
    st.session_state.filename = ""

class FlashcardEngine:
    """
    Motor de processamento de texto responsável por identificar padrões
    de perguntas e respostas baseados em heurísticas (Regex).
    """

    @staticmethod
    def parse_content(text: str, schema: str) -> List[Dict[str, str]]:
        """
        Extrai pares de flashcards do texto baseado no esquema selecionado.
        Retorna uma lista de dicionários {'Front': str, 'Back': str}.
        """
        results = []
        seen = set()

        if schema == "LEGISLATIVO (Artigos de Lei)":
            # Captura "Art. X" no início da linha, tolerando variados separadores (., -, :)
            regex = r'(?m)^\s*(Art\.\s*[\d\wº°]+)\s*[-:\s—.]+\s+([^.\n]+(?:\.[\s\S]*?[.;])?)'
            for front, back in re.findall(regex, text, re.MULTILINE):
                cf, cb = front.strip(), re.sub(r'\s+', ' ', back.strip())
                if cf and cb and cf not in seen:
                    results.append({"Front": cf, "Back": cb})
                    seen.add(cf)

        elif schema == "CHAVE-VALOR (Conceitos)":
            # Identifica termos curtos no início da linha seguidos de definição
            regex = r'(?m)^([^:\n\-.]{3,50})[:\-—]\s+([^\n]+(?:[\n\r](?!\s*[^:\n\-.]{3,50}[:\-—]).+)*)'
            for front, back in re.findall(regex, text):
                cf, cb = front.strip(), re.sub(r'\s+', ' ', back.strip())
                if len(cf) > 2 and len(cb) > 5 and cf not in seen:
                    results.append({"Front": cf, "Back": cb})
                    seen.add(cf)
        
        elif schema == "INTERROGATIVO (Perguntas e Respostas)":
            # Busca frases terminadas em interrogação seguidas de texto
            regex = r'([^.\n]+\?)\s*([^.\n]+)'
            for front, back in re.findall(regex, text):
                cf, cb = front.strip(), re.sub(r'\s+', ' ', back.strip())
                if cf and cb and cf not in seen:
                    results.append({"Front": cf, "Back": cb})
                    seen.add(cf)

        return results

def build_anki_package(dataframe: pd.DataFrame, deck_name_base: str) -> Optional[io.BytesIO]:
    """
    Converte o DataFrame processado em um pacote .apkg do Anki.
    Retorna um buffer de bytes ou None se não houver dados válidos.
    """
    m_id = random.randrange(1 << 30, 1 << 31)
    d_id = random.randrange(1 << 30, 1 << 31)
    safe_name = re.sub(r'[^\w\s-]', '', deck_name_base.split('.')[0]) or "Deck"
    
    style = """
    .card { font-family: sans-serif; text-align: center; color: #1E293B; background-color: white; padding: 20px; }
    .front-text { font-size: 22px; font-weight: 700; color: #111827; margin-bottom: 15px; }
    .back-text { font-size: 18px; color: #334155; line-height: 1.5; }
    hr { border: 0; height: 1px; background-color: #E2E8F0; margin: 20px 0; }
    """

    model = genanki.Model(m_id, 'FlashGen Clean Model',
        fields=[{'name': 'Front'}, {'name': 'Back'}],
        templates=[{
            'name': 'Default Card',
            'qfmt': '<div class="card"><div class="front-text">{{Front}}</div></div>',
            'afmt': '{{FrontSide}}<hr><div class="card"><div class="back-text">{{Back}}</div></div>',
        }], css=style)

    deck = genanki.Deck(d_id, f"FlashGen: {safe_name}")
    count = 0
    for _, row in dataframe.iterrows():
        if str(row['Front']).strip() and str(row['Back']).strip():
            deck.add_note(genanki.Note(model=model, fields=[str(row['Front']), str(row['Back'])]))
            count += 1
    
    if count == 0: return None

    output = io.BytesIO()
    genanki.Package(deck).write_to_file(output)
    output.seek(0)
    return output

def main():
    st.markdown("<h1>FLASH GENERATOR</h1>", unsafe_allow_html=True)

    # View: Upload e Seleção de Estratégia
    if st.session_state.step == 'UPLOAD':
        with st.container():
            st.markdown("<h4 style='text-align: center; color: #3B82F6; margin-bottom: 10px;'>1. Escolha o Padrão de Extração</h4>", unsafe_allow_html=True)
            
            schema_type = st.selectbox(
                "Padrão",
                options=["LEGISLATIVO (Artigos de Lei)", "CHAVE-VALOR (Conceitos)", "INTERROGATIVO (Perguntas e Respostas)"],
                label_visibility="collapsed"
            )
            
            st.markdown("<h4 style='text-align: center; color: #3B82F6; margin-top: 30px; margin-bottom: 10px;'>2. Envie o Documento</h4>", unsafe_allow_html=True)
            
            file = st.file_uploader("ARRASTE O ARQUIVO PDF", type="pdf")
            st.markdown("<div style='text-align: center; color: #64748B; margin-top: -10px;'>Arquivo em formato PDF</div>", unsafe_allow_html=True)

        if file:
            with st.spinner(f"Extraindo padrão: {schema_type}..."):
                try:
                    with pdfplumber.open(file) as pdf:
                        content = "\n".join([p.extract_text() or "" for p in pdf.pages[:15]])
                    
                    extracted_data = FlashcardEngine.parse_content(content, schema_type)
                    
                    if extracted_data:
                        st.session_state.data = extracted_data
                        st.session_state.filename = file.name
                        st.session_state.step = 'PREVIEW'
                        st.rerun()
                    else:
                        st.error("Nenhum padrão compatível encontrado neste PDF. Tente outra regra de extração.")
                except Exception as e:
                    st.error(f"Erro ao ler o arquivo: {e}")

    # View: Pré-visualização e Exportação
    elif st.session_state.step == 'PREVIEW':
        col_cancel, col_export = st.columns([1, 1])
        with col_cancel:
            if st.button("← CANCELAR / NOVO ARQUIVO"):
                reset_view()
                st.rerun()
        
        with st.container():
            df = pd.DataFrame(st.session_state.data)
            edited_df = st.data_editor(
                df,
                num_rows="dynamic",
                use_container_width=True,
                height=450,
                column_config={
                    "Front": st.column_config.TextColumn("FRONT (PERGUNTA)", width="medium"),
                    "Back": st.column_config.TextColumn("BACK (RESPOSTA)", width="large"),
                }
            )
            
            with col_export:
                if not edited_df.empty:
                    anki_file = build_anki_package(edited_df, st.session_state.filename)
                    if anki_file:
                         st.download_button(
                            label="↓ EXPORTAR DECK (.APKG)",
                            data=anki_file,
                            file_name=f"{st.session_state.filename.split('.')[0]}.apkg",
                            mime="application/octet-stream"
                        )

if __name__ == "__main__":
    main()
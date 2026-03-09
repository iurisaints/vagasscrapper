"""
Dashboard Streamlit do agregador de vagas.
Exibe vagas pendentes e permite Candidatar-se / Ignorar; dispara varredura pelo scraper.
"""

from typing import Optional

import streamlit as st

from src.database import Database
from src.repository.vaga_repository import VagaRepository
from src.scraper import run_varredura

st.set_page_config(page_title="vagasscrapper", layout="wide")


def carregar_pendentes() -> list:
    """Carrega vagas pendentes do banco."""
    db = Database()
    repo = VagaRepository(db)
    return repo.listar_pendentes()


def atualizar_status_vaga(vaga_id: int, status: str) -> None:
    """Atualiza status da vaga (aplicado ou ignorado)."""
    db = Database()
    repo = VagaRepository(db)
    repo.atualizar_status(vaga_id, status)


def rodar_varredura(palavras_chave: list, localidade: Optional[str] = None) -> dict:
    """Dispara o scraper com as palavras-chave e localidade e retorna o resultado."""
    return run_varredura(palavras_chave, localidade=localidade or None)


def main() -> None:
    st.title("vagasscrapper")
    st.markdown("Vagas **pendentes** — candidate-se ou ignore para organizar.")

    if "ultimo_link_aplicado" in st.session_state and st.session_state.ultimo_link_aplicado:
        link = st.session_state.ultimo_link_aplicado
        st.success(f"Vaga marcada como aplicado. [Abrir vaga]({link})")
        st.session_state.ultimo_link_aplicado = None

    with st.sidebar:
        st.header("Varredura")
        keywords = st.text_input(
            "Palavras-chave (separadas por espaço)",
            value="python desenvolvedor",
            help="Ex.: python backend frontend",
        )
        localidade = st.text_input(
            "Localidade",
            key="loc_input",
            value="",
            placeholder="Ex.: Brasil, São Paulo",
            help="Cidade ou região para refinar a busca.",
        )
        if st.button("Rodar Varredura agora"):
            if not keywords.strip():
                st.warning("Digite ao menos uma palavra-chave.")
            else:
                loc_val = (localidade or "").strip() or None
                msg_feedback = (
                    f"buscando vagas para {keywords.strip()} em {loc_val or 'todas as regiões'}..."
                )
                with st.spinner(msg_feedback):
                    try:
                        resultado = rodar_varredura(
                            keywords.strip().split(),
                            localidade=loc_val,
                        )
                        st.success(
                            f"LinkedIn: {resultado['linkedin_inseridas']} novas | "
                            f"Gupy: {resultado['gupy_inseridas']} novas"
                        )
                        st.caption(
                            f"Encontradas: LinkedIn {resultado['linkedin_encontradas']}, "
                            f"Gupy {resultado['gupy_encontradas']}"
                        )
                    except Exception as e:
                        st.error(
                            "Não foi possível concluir a varredura. "
                            "Verifique se o banco de dados está acessível e se o Playwright está instalado (playwright install chromium)."
                        )
                        st.error(f"Detalhe: {e}")
                st.rerun()

    try:
        vagas = carregar_pendentes()
    except Exception as e:
        st.error(f"Erro ao carregar vagas: {e}")
        st.info("Verifique as variáveis de ambiente (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME).")
        return

    if not vagas:
        st.info("Nenhuma vaga pendente. Use a barra lateral para rodar uma varredura.")
        return

    st.subheader(f"Total: {len(vagas)} vaga(s) pendente(s)")

    for v in vagas:
        with st.container():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(f"**{v.titulo}** — *{v.empresa}*")
                if v.localizacao:
                    st.caption(v.localizacao)
                st.caption(f"Plataforma: {v.plataforma}")
                if v.descricao:
                    st.caption(v.descricao[:300] + ("…" if len(v.descricao or "") > 300 else ""))
            with col2:
                st.link_button("Abrir vaga", v.link, use_container_width=True)
                btn_aplicar = st.button("Candidatar-se", key=f"aplicar_{v.id}")
                btn_ignorar = st.button("Ignorar", key=f"ignorar_{v.id}")
                if btn_aplicar:
                    atualizar_status_vaga(v.id, "aplicado")
                    st.session_state["ultimo_link_aplicado"] = v.link
                    st.rerun()
                if btn_ignorar:
                    atualizar_status_vaga(v.id, "ignorado")
                    st.success("Marcada como ignorada.")
                    st.rerun()
            st.divider()

    st.caption("Candidatar-se abre o link e marca como aplicado; Ignorar remove da lista de pendentes.")


if __name__ == "__main__":
    main()

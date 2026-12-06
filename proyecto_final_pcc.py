import streamlit as st
from streamlit_option_menu import option_menu
import streamlit.components.v1 as components
import pandas as pd
import random
import folium

# Configuración de la página
st.set_page_config(page_title="Luces, cámara y adivina la película", page_icon="🎬", layout="wide")

# --- FUNCIONES AUXILIARES ---
def normalizar_texto(texto):
    if not isinstance(texto, str):
        return ""
    return (
        texto.strip()
        .lower()
        .replace('á', 'a')
        .replace('é', 'e')
        .replace('í', 'i')
        .replace('ó', 'o')
        .replace('ú', 'u')
    )

@st.cache_data
def cargar_datos():
    nombre_archivo = 'Base de datos-películas.xlsx'
    df = pd.read_excel(nombre_archivo)
    df.columns = df.columns.str.strip()
    df['Género'] = df['Género'].astype(str).str.strip()
    df['Genero_filtro'] = df['Género'].apply(normalizar_texto)
    return df

def generar_mapa_html(fila):
    actores = str(fila["Actores principales"]).split(',')
    nacionalidades = str(fila["Nacionalidad (Estado)"]).replace(';', ',').split(',')
    lati_texto = str(fila['Latitud']).replace(';', ',').split(',')
    long_texto = str(fila['Longitud']).replace(';', ',').split(',')

    texto_imagen = str(fila['Imagen actores'])
    if ';' in texto_imagen:
        enlaces_imagenes = texto_imagen.split(';')
    else:
        enlaces_imagenes = texto_imagen.replace(', http', ';http').split(';')

    lati = [float(x.strip()) for x in lati_texto if x.strip() != '' and x.strip().lower() != 'nan']
    long = [float(x.strip()) for x in long_texto if x.strip() != '' and x.strip().lower() != 'nan']

    if len(lati) > 0 and len(long) > 0:
        mapa = folium.Map(location=[lati[0], long[0]], zoom_start=3, tiles=None, control_scale=True)
        folium.TileLayer(
            tiles='https://tile.openstreetmap.org/{z}/{x}/{y}.png',
            attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | Datos bajo licencia <a href="https://opendatacommons.org/licenses/odbl/">ODbL</a>',
            name='OpenStreetMap',
            referrer_policy='strict-origin',
        ).add_to(mapa)

        for j in range(len(lati)):
            nombre_actor = actores[j].strip() if j < len(actores) else f'Actor {j + 1}'
            lugar = nacionalidades[j].strip() if j < len(nacionalidades) else "Nacionalidad"
            url_foto = enlaces_imagenes[j].strip() if j < len(enlaces_imagenes) else ''

            ventana = (
                f"<div style='text-align: center;'>"
                f"<b>{nombre_actor}</b><br>{lugar}<br>"
                f"<img src='{url_foto}' width='100' style='border-radius: 8px; margin-top: 5px;'>"
                f"</div>"
            )
            folium.Marker(
                location=[lati[j], long[j]],
                popup=folium.Popup(ventana, max_width=200),
                tooltip=nombre_actor,
            ).add_to(mapa)
        return mapa._repr_html_()
    return None

# --- INICIALIZACIÓN DEL ESTADO (SESSION STATE) ---
if 'fase' not in st.session_state:
    st.session_state.fase = 'inicio'  # inicio, jugando, resultado_ronda, ronda_extra, fin
if 'ronda' not in st.session_state:
    st.session_state.ronda = 0
if 'intento' not in st.session_state:
    st.session_state.intento = 1
if 'puntaje' not in st.session_state:
    st.session_state.puntaje = 0
if 'aciertos' not in st.session_state:
    st.session_state.aciertos = 0
if 'peliculas_partida' not in st.session_state:
    st.session_state.peliculas_partida = None
if 'df_genero' not in st.session_state:
    st.session_state.df_genero = None
if 'mensaje_feedback' not in st.session_state:
    st.session_state.mensaje_feedback = ""
if 'acierto_actual' not in st.session_state:
    st.session_state.acierto_actual = False
if 'peli_extra' not in st.session_state:
    st.session_state.peli_extra = None

def reiniciar_juego():
    st.session_state.fase = 'inicio'
    st.session_state.ronda = 0
    st.session_state.intento = 1
    st.session_state.puntaje = 0
    st.session_state.aciertos = 0
    st.session_state.peliculas_partida = None
    st.session_state.mensaje_feedback = ""
    st.session_state.acierto_actual = False
    st.session_state.peli_extra = None

# --- MENÚ HORIZONTAL (SOLO 2 OPCIONES) ---
menu_seleccionado = option_menu(
    menu_title="🎬 Luces, cámara y adivina la película",
    options=['Jugar', 'Reglas de juego'],
    icons=['controller', 'info-circle-fill'],
    menu_icon="camera-reels-fill",
    default_index=0,
    orientation="horizontal"
)

try:
    df = cargar_datos()
except Exception as e:
    st.error(f"No se pudo cargar el archivo Excel. Asegúrate de subir 'Base de datos-películas.xlsx' a GitHub. Error: {e}")
    st.stop()

# ==========================================================
# SECCIÓN 1: JUGAR
# ==========================================================
if menu_seleccionado == 'Jugar':

    # Marcador superior
    if st.session_state.fase in ['jugando', 'resultado_ronda', 'ronda_extra']:
        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("🏆 Puntaje acumulado", f"{st.session_state.puntaje} pts")
        col_m2.metric("✅ Aciertos", f"{st.session_state.aciertos} / 5")
        if st.session_state.fase != 'ronda_extra':
            col_m3.metric("🎥 Ronda actual", f"{st.session_state.ronda + 1} de 5")
        else:
            col_m3.metric("🎲 Fase especial", "Ronda Extra")
        st.divider()

    # --- FASE: SELECCIÓN DE GÉNERO ---
    if st.session_state.fase == 'inicio':
        st.markdown("<h1 style='text-align: center; font-size: 38px;'>BIENVENIDO AL DESAFÍO DE CINE 🍿</h1>", unsafe_allow_html=True)
        
        texto_intro = """
        Pon a prueba tus conocimientos cinematográficos. Elige uno de nuestros 
        géneros disponibles y demuestra cuánto sabes adivinando 5 películas 
        seleccionadas al azar con ayuda de pistas sobre su director, elenco, 
        mapa de nacionalidades y trama.
        """
        col_izq, col_centro, col_der = st.columns([1, 2, 1])
        with col_centro:
            st.markdown(f"<div style='text-align: justify; font-size: 17px; margin-bottom: 20px;'>{texto_intro}</div>", unsafe_allow_html=True)
            
            generos_disponibles = df['Género'].unique().tolist()
            genero_elegido = st.selectbox("¿Qué género de película deseas jugar?", generos_disponibles)

            if st.button("🚀 Comenzar Partida", use_container_width=True, type="primary"):
                df_filtrado = df[df['Género'] == genero_elegido]
                st.session_state.df_genero = df_filtrado
                cantidad = min(5, len(df_filtrado))
                st.session_state.peliculas_partida = df_filtrado.sample(n=cantidad).reset_index(drop=True)
                st.session_state.ronda = 0
                st.session_state.intento = 1
                st.session_state.puntaje = 0
                st.session_state.aciertos = 0
                st.session_state.fase = 'jugando'
                st.rerun()

    # --- FASE: JUGANDO (5 RONDAS) ---
    elif st.session_state.fase == 'jugando':
        fila = st.session_state.peliculas_partida.iloc[st.session_state.ronda]
        titulo_real = str(fila['Películas']).strip()
        titulo_comparar = normalizar_texto(titulo_real)

        st.markdown(
            f"<h2 style='text-align: center;'>🎥 RONDA {st.session_state.ronda + 1} DE 5 — Intento {st.session_state.intento}</h2>",
            unsafe_allow_html=True
        )

        col_izq, col_centro, col_

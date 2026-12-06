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

# --- MENÚ HORIZONTAL (ESTILO PLANTILLA) ---
menu_seleccionado = option_menu(
    menu_title="🎬 Luces, cámara y adivina la película",
    options=['Jugar', 'Reglas del Juego', 'Catálogo'],
    icons=['controller', 'info-circle-fill', 'film'],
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

        col_izq, col_centro, col_der = st.columns([1, 3, 1])
        with col_centro:
            if st.session_state.mensaje_feedback:
                st.warning(st.session_state.mensaje_feedback)

            # INTENTO 1: DIRECTOR
            st.info(f"🎬 **Pista 1 (Director):** {fila['Director']}")

            # INTENTO 2: ACTORES
            if st.session_state.intento >= 2:
                st.caption(f"💡 Dato curioso: Otra obra de {fila['Director']} es **{fila['Película del director']}**")
                st.info(f"🎭 **Pista 2 (Actores principales):** {fila['Actores principales']}")

            # INTENTO 3: MAPA (USANDO components.html) + TRAMA
            if st.session_state.intento == 3:
                st.write(f"🗺️ **Ubicación de los actores:** {fila['Nacionalidad (Estado)']}")
                mapa_html = generar_mapa_html(fila)
                if mapa_html:
                    components.html(mapa_html, height=400)
                else:
                    st.caption("⚠️ Esta película no tiene coordenadas registradas para generar el mapa.")
                
                st.markdown(
                    f"<div style='background-color: #f0f2f6; padding: 15px; border-radius: 10px; text-align: justify; font-size: 16px; margin-top: 10px;'>"
                    f"<b>📖 Pista 3 (Trama):</b> {fila['Trama']}</div><br>",
                    unsafe_allow_html=True
                )

            # FORMULARIO DE RESPUESTA
            with st.form(key=f"form_ronda_{st.session_state.ronda}_int_{st.session_state.intento}"):
                respuesta = st.text_input("¿Cuál es la película?")
                submit = st.form_submit_button("✨ Adivinar película", use_container_width=True)

                if submit:
                    if not respuesta.strip():
                        st.warning("Por favor, escribe el nombre de una película.")
                    else:
                        if normalizar_texto(respuesta) == titulo_comparar:
                            st.session_state.puntaje += 100
                            st.session_state.aciertos += 1
                            st.session_state.acierto_actual = True
                            st.session_state.mensaje_feedback = ""
                            st.session_state.fase = 'resultado_ronda'
                            st.rerun()
                        else:
                            if st.session_state.intento < 3:
                                st.session_state.intento += 1
                                st.session_state.mensaje_feedback = "❌ ¡Incorrecto! Se ha desbloqueado una nueva pista."
                                st.rerun()
                            else:
                                st.session_state.acierto_actual = False
                                st.session_state.mensaje_feedback = ""
                                st.session_state.fase = 'resultado_ronda'
                                st.rerun()

    # --- FASE: RESULTADO DE LA RONDA (PÓSTER + BOTÓN TRÁILER) ---
    elif st.session_state.fase == 'resultado_ronda':
        fila = st.session_state.peliculas_partida.iloc[st.session_state.ronda]
        titulo_real = str(fila['Películas']).strip()

        if st.session_state.acierto_actual:
            st.success(f"✅ ¡Correcto! La película era **{titulo_real}**. Has ganado **100 puntos**.")
        else:
            st.error(f"❌ Incorrecto. La película correcta era: **{titulo_real}**")

        col1, col2 = st.columns([1, 2])
        with col1:
            if pd.notna(fila['Imagen del póster']):
                st.image(str(fila['Imagen del póster']).strip(), caption=titulo_real, width=250)
        with col2:
            st.subheader("📌 Ficha y datos curiosos")
            texto_ficha = f"""
            <b>🎬 Director:</b> {fila['Director']} ({fila['Año']})<br><br>
            <b>💬 Frase icónica:</b> <i>"{fila['Frases icónicas']}"</i><br><br>
            <b>📖 Sinopsis:</b> {fila['Trama']}
            """
            st.markdown(f"<div style='text-align: justify; font-size: 17px;'>{texto_ficha}</div><br>", unsafe_allow_html=True)

            # Botón estilo plantilla para ver el tráiler
            if pd.notna(fila['Teaser']):
                st.link_button("🎥 Ver Tráiler / Teaser en YouTube", str(fila['Teaser']).strip(), use_container_width=True)

        st.divider()
        col_b1, col_b2, col_b3 = st.columns([1, 2, 1])
        with col_b2:
            if st.button("Siguiente ronda ➡️", use_container_width=True, type="primary"):
                if st.session_state.ronda < 4:
                    st.session_state.ronda += 1
                    st.session_state.intento = 1
                    st.session_state.fase = 'jugando'
                else:
                    if st.session_state.aciertos >= 4:
                        st.session_state.fase = 'fin'
                    else:
                        # Filtrar películas con respuesta válida (Sí/No)
                        df_validas = st.session_state.df_genero[st.session_state.df_genero['Respuestas'].notna()]
                        if len(df_validas) == 0:
                            df_validas = st.session_state.df_genero
                        st.session_state.peli_extra = df_validas.sample(n=1).iloc[0]
                        st.session_state.fase = 'ronda_extra'
                st.rerun()

    # --- FASE: RONDA EXTRA (CON ENLACE A ESCENA RECORTADA EN DRIVE) ---
    elif st.session_state.fase == 'ronda_extra':
        peli_extra = st.session_state.peli_extra
        st.markdown("<h2 style='text-align: center;'>🎲 RONDA EXTRA DE 1 PREGUNTA (+50 PUNTOS)</h2>", unsafe_allow_html=True)
        
        col_izq, col_centro, col_der = st.columns([1, 2, 1])
        with col_centro:
            st.warning("Acertaste 3 o menos películas. ¡Responde esta pregunta sobre una escena para ganar 50 puntos extra!")
            st.subheader(f"🎬 Película: {peli_extra['Películas']}")

            # Integración de enlace a Google Drive igual que en tu plantilla
            if pd.notna(peli_extra['Escena recortada']):
                st.link_button(
                    "🎞️ Ver escena recortada en Google Drive",
                    str(peli_extra['Escena recortada']).strip(),
                    use_container_width=True
                )

            st.info(f"❓ **Pregunta:** {peli_extra['Pregunta de escena']}")
            respuesta_usuario = st.radio("¿Cuál es tu respuesta?", ["Sí", "No"], horizontal=True)

            if st.button("Enviar respuesta final", use_container_width=True, type="primary"):
                resp_normal = normalizar_texto(respuesta_usuario)
                resp_correcta = normalizar_texto(str(peli_extra['Respuestas']))

                if resp_normal == resp_correcta:
                    st.session_state.puntaje += 50
                    st.session_state.mensaje_feedback = "✅ ¡Correcto en la ronda extra! Ganaste 50 puntos."
                else:
                    st.session_state.mensaje_feedback = f"❌ Incorrecto. La respuesta correcta era: **{peli_extra['Respuestas']}**."
                
                st.session_state.fase = 'fin'
                st.rerun()

    # --- FASE: PANTALLA FINAL ---
    elif st.session_state.fase == 'fin':
        st.balloons()
        st.markdown("<h1 style='text-align: center;'>🏁 FIN DE LA PARTIDA 🏁</h1>", unsafe_allow_html=True)

        col_izq, col_centro, col_der = st.columns([1, 2, 1])
        with col_centro:
            if st.session_state.mensaje_feedback:
                if "✅" in st.session_state.mensaje_feedback:
                    st.success(st.session_state.mensaje_feedback)
                else:
                    st.error(st.session_state.mensaje_feedback)

            st.metric("🏆 Puntuación Final Acumulada", f"{st.session_state.puntaje} puntos")
            st.write(f"**Aciertos totales:** {st.session_state.aciertos} de 5 películas")

            if st.session_state.aciertos >= 4:
                ultima_fila = st.session_state.peliculas_partida.iloc[-1]
                st.success("🎉 ¡EXCELENTE TRABAJO! Acertaste 4 o más películas.")
                st.markdown(
                    f"<div style='text-align: justify; font-size: 16px; background-color: #f0f2f6; padding: 15px; border-radius: 10px;'>"
                    f"<b>🎬 Dato curioso sobre el rodaje de '{ultima_fila['Películas']}':</b> {ultima_fila['Curiosidad del rodaje']}</div><br>",
                    unsafe_allow_html=True
                )
            elif st.session_state.peli_extra is not None:
                peli_extra = st.session_state.peli_extra
                st.markdown(
                    f"<div style='text-align: justify; font-size: 16px; background-color: #f0f2f6; padding: 15px; border-radius: 10px;'>"
                    f"<b>💡 Dato curioso sobre el director ({peli_extra['Director']}):</b> {peli_extra['Curiosidad director']}</div><br>",
                    unsafe_allow_html=True
                )

            if st.button("🔄 Volver a jugar", use_container_width=True, type="primary"):
                reiniciar_juego()
                st.rerun()

# ==========================================================
# SECCIÓN 2: REGLAS DEL JUEGO
# ==========================================================
elif menu_seleccionado == 'Reglas del Juego':
    st.markdown("<h1 style='text-align: center; font-size: 38px;'>📖 REGLAS DEL JUEGO</h1>", unsafe_allow_html=True)
    
    col_izq, col_centro, col_der = st.columns([1, 2, 1])
    with col_centro:
        reglas_texto = """
        <b>1. Selección de género:</b> Elige entre Romance, Terror o Ciencia ficción. El sistema seleccionará 5 películas al azar de nuestra base de datos.<br><br>
        <b>2. Tres intentos por ronda:</b><br>
        • <b>Intento 1:</b> Recibes el nombre del director.<br>
        • <b>Intento 2:</b> Se revela otra película del director y los actores principales.<br>
        • <b>Intento 3:</b> Se despliega un mapa interactivo con las nacionalidades del elenco y la trama de la película.<br><br>
        <b>3. Puntaje:</b> Cada película adivinada suma <b>100 puntos</b> (máximo 500 puntos en las 5 rondas).<br><br>
        <b>4. Ronda Extra:</b> Si obtienes 3 aciertos o menos, accederás a una pregunta final sobre una escena recortada por <b>50 puntos adicionales</b>.
        """
        st.markdown(f"<div style='text-align: justify; font-size: 17px;'>{reglas_texto}</div>", unsafe_allow_html=True)

# ==========================================================
# SECCIÓN 3: CATÁLOGO DE PELÍCULAS
# ==========================================================
else:
    st.markdown("<h1 style='text-align: center; font-size: 38px;'>🎞️ EXPLORA NUESTRA BASE DE DATOS</h1>", unsafe_allow_html=True)
    genero_cat = st.selectbox("Filtrar por género:", df['Género'].unique().tolist())
    df_cat = df[df['Género'] == genero_cat]
    st.dataframe(df_cat[['Películas', 'Género', 'Año', 'Director', 'Actores principales']], use_container_width=True, hide_index=True)

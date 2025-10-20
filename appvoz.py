# streamlit_call_agente_voice.py - Interfaz de chat con Streamlit y reconocimiento de voz
# Este script implementa una aplicación web de chat con soporte de voz usando Streamlit

# Importar os para acceder a variables de entorno del sistema
import os
# Importar time para manejar pausas y tiempos de espera
import time
# Importar json para manipular datos en formato JSON (exportar conversaciones)
import json
# Importar io para manejar operaciones de entrada/salida en memoria (audio bytes)
import io
# Importar datetime para trabajar con fechas y marcas de tiempo
from datetime import datetime
# Importar tipos para anotaciones que mejoran la claridad del código
from typing import Optional, Dict, List
# Importar Streamlit para crear la interfaz web interactiva
import streamlit as st
# Importar cliente de Azure AI Projects para gestionar agentes de IA
from azure.ai.projects import AIProjectClient
# Importar autenticación por defecto de Azure
from azure.identity import DefaultAzureCredential
# Importar load_dotenv para cargar configuraciones desde archivo .env
from dotenv import load_dotenv
# Importar componente de grabación de audio para Streamlit
from audio_recorder_streamlit import audio_recorder
# Importar librería de reconocimiento de voz para convertir audio a texto
import speech_recognition as sr
# Importar gTTS para convertir texto a voz (Text-to-Speech)
from gtts import gTTS

# Cargar variables de entorno desde el archivo .env
# Esto permite configurar la conexión a Azure sin hardcodear credenciales
load_dotenv()


class ProductionAssistant:
    """
    Asistente de producción que reutiliza un agente existente
    y gestiona hilos de manera eficiente para la interfaz web de Streamlit
    """

    def __init__(self):
        """Inicializa las configuraciones y obtiene el ID del agente existente"""
        # Obtener la cadena de conexión del proyecto Azure desde variables de entorno
        # Esta cadena contiene toda la información de conexión al proyecto
        self.connection_string = os.getenv("PROJECT_CONNECTION_STRING")

        # Obtener el ID del agente de Azure AI configurado
        # Este agente ya debe existir en Azure AI
        self.agent_id = os.getenv("AZURE_AGENT_ID")

        # Obtener el nombre del modelo de IA a utilizar (ej: gpt-4, gpt-35-turbo)
        self.model = os.getenv("MODEL_DEPLOYMENT_NAME")

        # Días que se mantendrán los hilos antes de eliminarlos (30 por defecto)
        self.retention_days = int(os.getenv("THREAD_RETENTION_DAYS", "30"))

        # Número máximo de hilos permitidos por usuario (5 por defecto)
        self.max_threads_per_user = int(os.getenv("MAX_THREADS_PER_USER", "5"))

        # Determinar si la limpieza automática está habilitada
        # Convierte el string a booleano (true/false)
        self.auto_cleanup = os.getenv("AUTO_CLEANUP_ENABLED", "true").lower() == "true"

        # Verificar que el agente configurado existe en Azure antes de continuar
        self._verify_agent()

    def _get_client(self):
        """Crea un nuevo cliente para cada operación"""
        # Crear y retornar un cliente de Azure AI Projects
        # Se crea uno nuevo por cada operación para evitar problemas de estado
        return AIProjectClient.from_connection_string(
            # Usar DefaultAzureCredential para autenticación automática
            credential=DefaultAzureCredential(),
            # Pasar la cadena de conexión del proyecto
            conn_str=self.connection_string
        )

    def _verify_agent(self):
        """Verifica que el agente configurado existe"""
        try:
            # Obtener una instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Intentar obtener el agente desde Azure usando su ID
                # Si no existe, lanzará una excepción
                agent = client.agents.get_agent(agent_id=self.agent_id)
                # Si llegamos aquí, el agente existe y está accesible
                return True
        except Exception as e:
            # Si hay un error, mostrarlo en la interfaz de Streamlit
            # st.error muestra un mensaje de error rojo en la interfaz
            st.error(f"Error: No se pudo verificar el agente {self.agent_id}")
            # Mostrar los detalles técnicos del error
            st.error(f"Detalles: {e}")
            # Retornar False indicando que la verificación falló
            return False

    def create_thread(self) -> Optional[str]:
        """
        Crea un nuevo hilo de conversación

        Returns:
            ID del hilo creado
        """
        try:
            # Obtener una instancia del cliente
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Crear un nuevo hilo en Azure AI
                # Un hilo mantiene el historial de conversación
                thread = client.agents.create_thread()
                # Retornar el ID único del hilo creado
                return thread.id
        except Exception as e:
            # Si hay error, mostrarlo en la interfaz de Streamlit
            st.error(f"Error creando hilo: {e}")
            # Retornar None indicando que la operación falló
            return None

    def send_message(self, thread_id: str, user_message: str) -> Optional[str]:
        """
        Envía un mensaje al asistente y obtiene la respuesta

        Args:
            thread_id: ID del hilo de conversación
            user_message: Mensaje del usuario

        Returns:
            Respuesta del asistente o None si hay error
        """
        try:
            # Obtener una instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Crear un mensaje del usuario en el hilo
                message = client.agents.create_message(
                    # ID del hilo donde agregar el mensaje
                    thread_id=thread_id,
                    # Rol del mensaje (user, assistant, system)
                    role="user",
                    # Contenido textual del mensaje
                    content=user_message
                )

                # Ejecutar el asistente para que procese el mensaje
                # Esto inicia el procesamiento del mensaje por el agente
                run = client.agents.create_run(
                    # Hilo que contiene los mensajes a procesar
                    thread_id=thread_id,
                    # ID del agente que procesará los mensajes
                    agent_id=self.agent_id
                )

                # Crear barra de progreso visual para mostrar al usuario
                # st.progress muestra una barra de progreso en la interfaz
                progress_bar = st.progress(0)
                # Crear un contenedor vacío para mostrar el estado textual
                status_text = st.empty()

                # Establecer límite máximo de 60 segundos de espera
                max_iterations = 60  # 60 segundos máximo
                # Contador de iteraciones para el timeout
                iteration = 0

                # Bucle que espera mientras el asistente procesa
                # Estados: queued (en cola), in_progress (procesando), requires_action (requiere acción)
                while run.status in ["queued", "in_progress", "requires_action"]:
                    # Esperar 1 segundo antes de verificar nuevamente
                    time.sleep(1)
                    # Incrementar el contador de iteraciones
                    iteration += 1
                    # Calcular el progreso (0.0 a 0.99) basado en iteraciones
                    # Se limita a 0.99 para no mostrar 100% hasta completar
                    progress = min(iteration / max_iterations, 0.99)
                    # Actualizar la barra de progreso visual
                    progress_bar.progress(progress)
                    # Actualizar el texto del estado mostrando el estado actual
                    status_text.text(f"Procesando... ({run.status})")

                    # Obtener el estado actualizado de la ejecución
                    run = client.agents.get_run(
                        thread_id=thread_id,
                        run_id=run.id
                    )

                    # Verificar si se ha excedido el tiempo máximo de espera
                    if iteration >= max_iterations:
                        # Mostrar mensaje de timeout
                        status_text.text("⚠️ Timeout - la respuesta está tardando demasiado")
                        # Eliminar la barra de progreso de la interfaz
                        progress_bar.empty()
                        # Retornar None indicando que hubo timeout
                        return None

                # Si llegamos aquí, el procesamiento se completó exitosamente
                # Actualizar la barra de progreso a 100%
                progress_bar.progress(1.0)
                # Mostrar mensaje de completado
                status_text.text("✅ Completado")
                # Esperar medio segundo para que el usuario vea el mensaje
                time.sleep(0.5)
                # Limpiar la barra de progreso de la interfaz
                progress_bar.empty()
                # Limpiar el texto de estado de la interfaz
                status_text.empty()

                # Obtener todos los mensajes del hilo
                # Esto incluye el mensaje del usuario y la respuesta del asistente
                messages = client.agents.list_messages(thread_id=thread_id)

                # Extraer la respuesta más reciente del asistente
                # data[0] es el mensaje más reciente
                # content[0] es el primer bloque de contenido
                # text.value es el texto real de la respuesta
                assistant_response = messages.data[0].content[0].text.value
                # Retornar la respuesta del asistente
                return assistant_response

        except Exception as e:
            # Si hay error en cualquier parte del proceso, mostrarlo
            st.error(f"Error enviando mensaje: {e}")
            # Retornar None indicando que la operación falló
            return None

    def delete_thread(self, thread_id: str):
        """
        Elimina un hilo específico

        Args:
            thread_id: ID del hilo a eliminar
        """
        try:
            # Obtener una instancia del cliente
            client = self._get_client()
            # Usar context manager para gestión segura
            with client:
                # Eliminar el hilo del servicio de Azure
                # Esto borra permanentemente el historial del hilo
                client.agents.delete_thread(thread_id=thread_id)
                # Retornar True indicando éxito
                return True
        except Exception as e:
            # Si hay error al eliminar, mostrarlo en la interfaz
            st.error(f"Error eliminando hilo: {e}")
            # Retornar False indicando que la operación falló
            return False

    def get_conversation_history(self, thread_id: str) -> List[Dict]:
        """
        Obtiene el historial completo de conversación

        Args:
            thread_id: ID del hilo

        Returns:
            Lista de mensajes con rol y contenido
        """
        try:
            # Obtener una instancia del cliente
            client = self._get_client()
            # Usar context manager para gestión segura
            with client:
                # Obtener todos los mensajes del hilo desde Azure
                messages = client.agents.list_messages(thread_id=thread_id)

                # Inicializar lista vacía para el historial
                history = []
                # Iterar sobre los mensajes en orden cronológico inverso
                # reversed() invierte el orden para mostrar del más antiguo al más reciente
                for msg in reversed(messages.data):  # Invertir para orden cronológico
                    # Agregar cada mensaje al historial como un diccionario
                    history.append({
                        # Rol del mensaje (user o assistant)
                        "role": msg.role,
                        # Contenido textual del mensaje
                        "content": msg.content[0].text.value,
                        # Marca de tiempo de creación del mensaje
                        "timestamp": msg.created_at
                    })

                # Retornar la lista completa del historial
                return history
        except Exception as e:
            # Si hay error obteniendo el historial, mostrarlo
            st.error(f"Error obteniendo historial: {e}")
            # Retornar lista vacía en caso de error
            return []


def transcribe_audio(audio_bytes):
    """
    Convierte audio a texto usando speech recognition

    Args:
        audio_bytes: Bytes del audio grabado

    Returns:
        Texto transcrito o None si hay error
    """
    # Verificar si se recibieron datos de audio
    if audio_bytes is None:
        # Si no hay audio, retornar None
        return None

    try:
        # Crear una instancia del reconocedor de voz
        # Este objeto se encarga de procesar el audio
        recognizer = sr.Recognizer()

        # Convertir los bytes del audio a un objeto AudioFile
        # io.BytesIO crea un objeto de archivo en memoria desde los bytes
        audio_data = sr.AudioFile(io.BytesIO(audio_bytes))

        # Usar context manager para abrir el archivo de audio
        with audio_data as source:
            # Ajustar el reconocedor para compensar el ruido ambiental
            # duration=0.5 analiza los primeros 0.5 segundos para detectar ruido de fondo
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            # Grabar/leer todo el contenido del audio desde el archivo
            audio = recognizer.record(source)

        # Reconocer el audio usando el servicio de Google Speech Recognition
        # language='es-ES' especifica español de España como idioma
        text = recognizer.recognize_google(audio, language='es-ES')
        # Retornar el texto transcrito
        return text

    except sr.UnknownValueError:
        # Esta excepción se lanza cuando el audio no se puede entender
        # Mostrar advertencia amarilla en la interfaz
        st.warning("No se pudo entender el audio. Por favor, intenta de nuevo.")
        # Retornar None indicando que no hubo transcripción
        return None
    except sr.RequestError as e:
        # Esta excepción se lanza cuando hay problemas con el servicio de reconocimiento
        # Puede ser falta de conexión a internet o problemas del servicio de Google
        st.error(f"Error en el servicio de reconocimiento de voz: {e}")
        # Retornar None indicando fallo
        return None
    except Exception as e:
        # Capturar cualquier otra excepción no esperada
        st.error(f"Error procesando audio: {e}")
        # Retornar None indicando fallo
        return None


def text_to_speech(text: str, lang: str = 'es') -> Optional[bytes]:
    """
    Convierte texto a voz usando gTTS (Google Text-to-Speech)

    Args:
        text: Texto a convertir a voz
        lang: Código de idioma (por defecto 'es' para español)

    Returns:
        Bytes del audio generado o None si hay error
    """
    try:
        # Crear objeto de BytesIO para almacenar el audio en memoria
        audio_fp = io.BytesIO()

        # Crear objeto gTTS con el texto y el idioma
        # slow=False genera voz a velocidad normal (True sería más lento)
        tts = gTTS(text=text, lang=lang, slow=False)

        # Guardar el audio en el objeto BytesIO
        tts.write_to_fp(audio_fp)

        # Mover el puntero al inicio del archivo para poder leerlo
        audio_fp.seek(0)

        # Retornar los bytes del audio
        return audio_fp.read()

    except Exception as e:
        # Si hay error en la generación de voz, mostrarlo
        st.error(f"Error generando audio de voz: {e}")
        # Retornar None indicando fallo
        return None


def initialize_session_state():
    """Inicializa el estado de la sesión de Streamlit"""
    # Streamlit mantiene el estado entre re-renderizados usando st.session_state
    # Verificar si la clave "messages" ya existe en el estado de sesión
    if "messages" not in st.session_state:
        # Si no existe, inicializarla como una lista vacía
        # Esta lista almacenará todos los mensajes del chat
        st.session_state.messages = []

    # Verificar si la clave "thread_id" ya existe
    if "thread_id" not in st.session_state:
        # Inicializar como None (sin hilo activo)
        # Se creará un hilo cuando el usuario envíe el primer mensaje
        st.session_state.thread_id = None

    # Verificar si ya existe una instancia del asistente
    if "assistant" not in st.session_state:
        # Crear una instancia del ProductionAssistant
        # Solo se crea una vez y se reutiliza en toda la sesión
        st.session_state.assistant = ProductionAssistant()

    # Verificar si existe el modo de conversación
    if "conversation_mode" not in st.session_state:
        # Inicializar el modo como "Persistente" por defecto
        # Puede ser "Persistente" o "Temporal"
        st.session_state.conversation_mode = "Persistente"

    # Verificar si existe el contador de mensajes
    if "message_count" not in st.session_state:
        # Inicializar el contador en 0
        # Se incrementa cada vez que se envía un mensaje
        st.session_state.message_count = 0

    # Verificar si existe la marca de tiempo de inicio de sesión
    if "session_start_time" not in st.session_state:
        # Guardar el momento actual como inicio de sesión
        # Se usa para calcular la duración de la sesión
        st.session_state.session_start_time = datetime.now()

    # Verificar si existe el texto transcrito del audio
    if "audio_text" not in st.session_state:
        # Inicializar como None (sin texto transcrito)
        # Se actualiza cuando se transcribe un audio
        st.session_state.audio_text = None

    # Verificar si existe el registro de los últimos bytes de audio
    if "last_audio_bytes" not in st.session_state:
        # Inicializar como None
        # Se usa para evitar transcribir el mismo audio múltiples veces
        st.session_state.last_audio_bytes = None

    # Verificar si existe un mensaje pendiente de envío
    if "pending_message" not in st.session_state:
        # Inicializar como None
        # Se usa para manejar el envío de mensajes transcritos desde audio
        st.session_state.pending_message = None

    # NUEVO: Bandera para indicar si el mensaje provino de voz
    if "message_from_voice" not in st.session_state:
        # Inicializar como False
        # Se usa para determinar si se debe reproducir audio de la respuesta
        st.session_state.message_from_voice = False

    # NUEVO: Almacenar el audio de la respuesta del asistente
    if "response_audio" not in st.session_state:
        # Inicializar como None
        # Se actualiza cuando se genera audio de la respuesta
        st.session_state.response_audio = None


def export_conversation():
    """Exporta la conversación a un archivo JSON"""
    # Verificar si hay mensajes para exportar
    if st.session_state.messages:
        # Crear un diccionario con todos los datos de la conversación
        conversation_data = {
            # ID del hilo de Azure AI
            "thread_id": st.session_state.thread_id,
            # Modo de conversación (Persistente o Temporal)
            "mode": st.session_state.conversation_mode,
            # Hora de inicio de la sesión en formato ISO
            "start_time": st.session_state.session_start_time.isoformat(),
            # Hora actual de exportación en formato ISO
            "export_time": datetime.now().isoformat(),
            # Número total de mensajes intercambiados
            "message_count": st.session_state.message_count,
            # Lista completa de mensajes (usuario y asistente)
            "messages": st.session_state.messages
        }

        # Convertir el diccionario a una cadena JSON formateada
        # indent=2 hace el JSON más legible con indentación
        # ensure_ascii=False permite caracteres especiales (acentos, ñ, etc.)
        json_str = json.dumps(conversation_data, indent=2, ensure_ascii=False)

        # Crear nombre de archivo único usando timestamp
        # Formato: conversacion_YYYYMMDD_HHMMSS.json
        filename = f"conversacion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        # Retornar el JSON como string y el nombre del archivo
        return json_str, filename
    # Si no hay mensajes, retornar None para ambos valores
    return None, None


def clear_conversation():
    """Limpia la conversación actual"""
    # Verificar si existe un hilo activo y si el modo es Temporal
    if st.session_state.thread_id and st.session_state.conversation_mode == "Temporal":
        # Eliminar el hilo del servicio de Azure
        # Los hilos persistentes no se eliminan automáticamente
        st.session_state.assistant.delete_thread(st.session_state.thread_id)

    # Reiniciar la lista de mensajes a vacía
    st.session_state.messages = []
    # Resetear el ID del hilo a None (sin hilo activo)
    st.session_state.thread_id = None
    # Reiniciar el contador de mensajes a 0
    st.session_state.message_count = 0
    # Establecer nuevo tiempo de inicio de sesión
    st.session_state.session_start_time = datetime.now()
    # Limpiar cualquier texto de audio transcrito
    st.session_state.audio_text = None
    # Limpiar el registro de bytes de audio
    st.session_state.last_audio_bytes = None
    # Limpiar cualquier mensaje pendiente
    st.session_state.pending_message = None
    # Limpiar bandera de mensaje de voz
    st.session_state.message_from_voice = False
    # Limpiar audio de respuesta
    st.session_state.response_audio = None


def main():
    """Función principal de la aplicación Streamlit"""

    # Configurar la página web de Streamlit con parámetros personalizados
    st.set_page_config(
        # Título que aparece en la pestaña del navegador
        page_title="Sika AI Assistant",
        # Emoji que aparece como ícono en la pestaña del navegador
        page_icon="🎤",
        # Layout "wide" usa todo el ancho de la pantalla (en lugar de centrado)
        layout="wide",
        # La barra lateral (sidebar) comienza expandida al cargar la página
        initial_sidebar_state="expanded"
    )

    # Llamar a la función que inicializa todas las variables de estado de sesión
    # Esto se ejecuta solo una vez cuando el usuario accede a la aplicación
    initialize_session_state()

    # Mostrar el título principal de la aplicación en la interfaz
    st.title("🎤 Sika AI Assistant")
    # Agregar una línea horizontal separadora para mejor organización visual
    st.markdown("---")

    # Crear la barra lateral (sidebar) en el lado izquierdo de la interfaz
    # with st.sidebar permite agrupar todos los elementos que van en la barra lateral
    with st.sidebar:
        # Mostrar encabezado de la sección de configuración
        st.header("⚙️ Configuración")

        # Crear botones de radio para seleccionar el modo de conversación
        conversation_mode = st.radio(
            # Etiqueta del grupo de opciones
            "Modo de Conversación:",
            # Opciones disponibles para seleccionar
            ["Persistente", "Temporal"],
            # Determinar cuál opción está seleccionada por defecto
            # Si el modo actual es Persistente, index=0, si no, index=1
            index=0 if st.session_state.conversation_mode == "Persistente" else 1,
            # Texto de ayuda que aparece al pasar el mouse sobre el control
            help="Persistente: mantiene el historial entre sesiones. Temporal: se elimina al cerrar."
        )

        # Verificar si el usuario cambió el modo de conversación
        if conversation_mode != st.session_state.conversation_mode:
            # Actualizar el modo en el estado de sesión
            st.session_state.conversation_mode = conversation_mode
            # Mostrar mensaje informativo (azul) confirmando el cambio
            st.info(f"Modo cambiado a: {conversation_mode}")

        # Agregar separador visual
        st.markdown("---")

        # Sección de estadísticas de la sesión
        st.header("📊 Estadísticas")
        # Mostrar métrica con el número de mensajes enviados
        # st.metric muestra un valor destacado con etiqueta
        st.metric("Mensajes enviados", st.session_state.message_count)

        # Verificar si existe un hilo activo
        if st.session_state.thread_id:
            # Mostrar el ID del hilo en un campo de texto deshabilitado (solo lectura)
            # Esto permite al usuario ver y copiar el ID si lo necesita
            st.text_input("Thread ID:", st.session_state.thread_id, disabled=True)

        # Calcular el tiempo transcurrido desde el inicio de la sesión
        # Restar la hora de inicio de la hora actual
        session_duration = datetime.now() - st.session_state.session_start_time
        # Convertir los segundos totales a minutos (número entero)
        minutes = int(session_duration.total_seconds() / 60)
        # Mostrar el tiempo de sesión como métrica
        st.metric("Tiempo de sesión", f"{minutes} min")

        # Agregar separador visual
        st.markdown("---")

        # Sección de información del sistema
        st.header("ℹ️ Información")
        # Mostrar el nombre del modelo de IA configurado
        # Si no está configurado, mostrar 'N/A'
        st.text(f"Modelo: {os.getenv('MODEL_DEPLOYMENT_NAME', 'N/A')}")
        # Mostrar los primeros 20 caracteres del ID del agente
        # Se trunca para ahorrar espacio en la interfaz
        st.text(f"Agent ID: {os.getenv('AZURE_AGENT_ID', 'N/A')[:20]}...")

        # Agregar separador visual
        st.markdown("---")

        # Sección de botones de acción
        st.header("🔧 Acciones")

        # Crear dos columnas para organizar los botones lado a lado
        col1, col2 = st.columns(2)

        # Primera columna: Botón de limpiar chat
        with col1:
            # Crear botón para limpiar la conversación
            # use_container_width=True hace que el botón ocupe todo el ancho disponible
            if st.button("🗑️ Limpiar Chat", use_container_width=True):
                # Llamar a la función que limpia la conversación
                clear_conversation()
                # Forzar la recarga de la aplicación para reflejar los cambios
                st.rerun()

        # Segunda columna: Botón de nueva sesión
        with col2:
            # Botón para iniciar una nueva sesión (hace lo mismo que limpiar)
            if st.button("🔄 Nueva Sesión", use_container_width=True):
                # Limpiar la conversación actual
                clear_conversation()
                # Recargar la aplicación
                st.rerun()

        # Botón de exportar (solo visible si hay mensajes)
        # Verificar si existen mensajes en la conversación
        if st.session_state.messages:
            # Obtener el JSON de la conversación y el nombre del archivo
            json_str, filename = export_conversation()
            # Verificar que se generó el JSON correctamente
            if json_str:
                # Crear botón de descarga
                # Este botón permite al usuario descargar la conversación
                st.download_button(
                    # Texto del botón
                    label="📥 Exportar Conversación",
                    # Datos a descargar (el JSON como string)
                    data=json_str,
                    # Nombre del archivo que se descargará
                    file_name=filename,
                    # Tipo MIME para archivos JSON
                    mime="application/json",
                    # Hacer que el botón ocupe todo el ancho
                    use_container_width=True
                )

    # Área principal de chat (contenido central de la página)

    # Mensaje de bienvenida - solo se muestra si no hay mensajes en la conversación
    # Verificar si la lista de mensajes está vacía
    if not st.session_state.messages:
        # Mostrar mensaje informativo de bienvenida (caja azul)
        st.info("👋 ¡Bienvenido! Escribe tu pregunta o usa el micrófono para hablar.")

        # Sección de preguntas sugeridas para ayudar al usuario a comenzar
        st.markdown("### 💡 Preguntas sugeridas:")
        # Crear dos columnas para organizar los botones de preguntas sugeridas
        col1, col2 = st.columns(2)

        # Primera columna con la primera pregunta sugerida
        with col1:
            # Botón con texto de la pregunta sugerida
            if st.button("¿Qué modelo de equipo Air-Less se recomienda?"):
                # Cuando se hace clic, guardar la pregunta completa en el estado de sesión
                # Esta pregunta se enviará automáticamente al asistente
                st.session_state.suggested_question = "¿Qué modelo de equipo Air-Less se recomienda para la aplicación y cuál es la presión de trabajo sugerida?"
                # Recargar la aplicación para procesar la pregunta
                st.rerun()

        # Segunda columna con la segunda pregunta sugerida
        with col2:
            # Botón con otra pregunta sugerida
            if st.button("¿Cuáles son las especificaciones técnicas?"):
                # Guardar la pregunta en el estado de sesión
                st.session_state.suggested_question = "¿Cuáles son las especificaciones técnicas del producto?"
                # Recargar para procesar la pregunta
                st.rerun()

    # Mostrar todo el historial de mensajes de la conversación
    # Iterar sobre cada mensaje en la lista de mensajes
    for message in st.session_state.messages:
        # Crear un contenedor de mensaje de chat con el rol apropiado (user o assistant)
        # st.chat_message estiliza automáticamente según el rol
        with st.chat_message(message["role"]):
            # Mostrar el contenido del mensaje con formato markdown
            st.markdown(message["content"])

            # Verificar si el mensaje tiene marca de tiempo
            if "timestamp" in message:
                # Mostrar la marca de tiempo en texto pequeño (caption)
                st.caption(f"🕒 {message['timestamp']}")

    # NUEVO: Reproducir audio de respuesta si existe
    if st.session_state.response_audio:
        # Mostrar reproductor de audio con autoplay
        st.audio(st.session_state.response_audio, format='audio/mp3', autoplay=True)
        # Limpiar el audio después de mostrarlo para evitar reproducción repetida
        st.session_state.response_audio = None

    # Sección de entrada de voz y texto
    st.markdown("### 💬 Envía tu mensaje:")

    # Crear dos columnas con proporciones 1:3 (voz : texto)
    # La columna de voz es más pequeña, la de texto es más grande
    col_voice, col_text = st.columns([1, 3])

    # Columna de entrada de voz
    with col_voice:
        # Etiqueta de la sección de voz
        st.markdown("**🎤 Grabar voz:**")
        # Componente de grabador de audio
        # Retorna los bytes del audio grabado cuando el usuario graba
        audio_bytes = audio_recorder(
            # No mostrar texto en el botón (solo ícono)
            text="",
            # Color rojo cuando está grabando
            recording_color="#e74c3c",
            # Color azul cuando no está grabando
            neutral_color="#3498db",
            # Ícono de micrófono de FontAwesome
            icon_name="microphone",
            # Tamaño del ícono
            icon_size="2x",
        )

        # Procesar el audio solo si es nuevo (diferente al último procesado)
        # Esto evita transcribir el mismo audio múltiples veces
        if audio_bytes and audio_bytes != st.session_state.last_audio_bytes:
            # Guardar los bytes actuales como los últimos procesados
            st.session_state.last_audio_bytes = audio_bytes
            # Mostrar spinner mientras se transcribe
            with st.spinner("🎙️ Transcribiendo audio..."):
                # Llamar a la función que convierte audio a texto
                transcribed_text = transcribe_audio(audio_bytes)
                # Si la transcripción fue exitosa
                if transcribed_text:
                    # Guardar el texto transcrito en el estado de sesión
                    st.session_state.audio_text = transcribed_text
                    # Recargar la aplicación para mostrar el texto transcrito
                    st.rerun()

    # Inicializar variable para el input del usuario
    user_input = None
    # Verificar si hay texto transcrito para mostrar
    if st.session_state.audio_text:
        # Mostrar el texto transcrito en una caja informativa azul
        st.info(f"🎙️ **Texto transcrito:** {st.session_state.audio_text}")
        # Crear dos columnas para los botones de enviar y cancelar
        col_send, col_cancel = st.columns([1, 1])

        # Columna con botón de enviar
        with col_send:
            # Botón principal (azul) para enviar el mensaje transcrito
            if st.button("📤 Enviar mensaje transcrito", use_container_width=True, type="primary", key="send_audio"):
                # Guardar el mensaje transcrito como pendiente de procesar
                st.session_state.pending_message = st.session_state.audio_text
                # NUEVO: Marcar que este mensaje proviene de voz
                st.session_state.message_from_voice = True
                # Limpiar el texto transcrito mostrado
                st.session_state.audio_text = None
                # NO limpiar last_audio_bytes para evitar retranscripción del mismo audio
                # Recargar para procesar el mensaje
                st.rerun()

        # Columna con botón de cancelar
        with col_cancel:
            # Botón para cancelar/descartar el texto transcrito
            if st.button("❌ Cancelar", use_container_width=True, key="cancel_audio"):
                # Solo limpiar el texto transcrito, NO los bytes de audio
                # Esto previene que se vuelva a transcribir automáticamente
                st.session_state.audio_text = None
                # Recargar la aplicación
                st.rerun()

    # Columna de entrada de texto
    with col_text:
        # Etiqueta de la sección de texto
        st.markdown("**⌨️ Escribir texto:**")
        # Input de chat estilo WhatsApp en la parte inferior
        # Retorna el texto cuando el usuario presiona Enter o hace clic en enviar
        user_input = st.chat_input("Escribe tu mensaje aquí o usa el micrófono...")

    # Manejar mensaje pendiente proveniente de audio transcrito
    # Verificar si existe un mensaje pendiente en el estado de sesión
    if "pending_message" in st.session_state and st.session_state.pending_message:
        # Asignar el mensaje pendiente como input del usuario
        user_input = st.session_state.pending_message
        # Limpiar el mensaje pendiente después de asignarlo
        st.session_state.pending_message = None

    # Manejar pregunta sugerida (de los botones de preguntas rápidas)
    # Verificar si hay una pregunta sugerida guardada
    if "suggested_question" in st.session_state:
        # Asignar la pregunta sugerida como input del usuario
        user_input = st.session_state.suggested_question
        # Eliminar la pregunta sugerida del estado de sesión
        del st.session_state.suggested_question

    # Procesar el mensaje del usuario (si hay alguno)
    # user_input puede venir de: texto escrito, audio transcrito, o pregunta sugerida
    if user_input:

        # Verificar si existe un hilo de conversación activo
        if not st.session_state.thread_id:
            # Si no existe, crear uno nuevo antes de enviar el mensaje
            with st.spinner("Creando nueva sesión..."):
                # Llamar al método para crear un hilo en Azure
                thread_id = st.session_state.assistant.create_thread()
                # Verificar que el hilo se creó correctamente
                if thread_id:
                    # Guardar el ID del hilo en el estado de sesión
                    st.session_state.thread_id = thread_id
                else:
                    # Si falló la creación, mostrar error y detener la ejecución
                    st.error("No se pudo crear la sesión. Por favor, intenta de nuevo.")
                    st.stop()

        # Crear objeto de mensaje del usuario con metadatos
        # Obtener timestamp actual en formato legible
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # Crear diccionario con los datos del mensaje
        user_message = {
            # Rol del mensaje (user)
            "role": "user",
            # Contenido textual del mensaje
            "content": user_input,
            # Marca de tiempo de creación
            "timestamp": timestamp
        }
        # Agregar el mensaje al historial de mensajes
        st.session_state.messages.append(user_message)
        # Incrementar el contador de mensajes
        st.session_state.message_count += 1

        # Mostrar el mensaje del usuario en la interfaz
        with st.chat_message("user"):
            # Renderizar el contenido del mensaje
            st.markdown(user_input)
            # Mostrar la marca de tiempo en texto pequeño
            st.caption(f"🕒 {timestamp}")

        # Obtener y mostrar la respuesta del asistente
        with st.chat_message("assistant"):
            # Mostrar spinner mientras el asistente procesa
            with st.spinner("El asistente está pensando..."):
                # Enviar el mensaje al asistente y obtener respuesta
                response = st.session_state.assistant.send_message(
                    # ID del hilo de conversación
                    st.session_state.thread_id,
                    # Mensaje del usuario
                    user_input
                )

            # Verificar si se recibió una respuesta válida
            if response:
                # Mostrar la respuesta del asistente
                st.markdown(response)
                # Obtener timestamp de la respuesta
                response_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                # Mostrar la marca de tiempo
                st.caption(f"🕒 {response_timestamp}")

                # Crear objeto de mensaje del asistente
                assistant_message = {
                    # Rol del mensaje (assistant)
                    "role": "assistant",
                    # Contenido de la respuesta
                    "content": response,
                    # Marca de tiempo
                    "timestamp": response_timestamp
                }
                # Agregar la respuesta al historial de mensajes
                st.session_state.messages.append(assistant_message)
                # Incrementar el contador de mensajes
                st.session_state.message_count += 1

                # NUEVO: Si el mensaje provino de voz, generar audio de la respuesta
                if st.session_state.message_from_voice:
                    # Mostrar indicador de que se está generando audio
                    with st.spinner("🔊 Generando audio de respuesta..."):
                        # Convertir la respuesta a audio
                        audio_bytes = text_to_speech(response)
                        # Verificar que se generó el audio correctamente
                        if audio_bytes:
                            # Guardar el audio en el estado de sesión para reproducirlo
                            st.session_state.response_audio = audio_bytes

                    # Resetear la bandera de mensaje de voz
                    st.session_state.message_from_voice = False
            else:
                # Si no se obtuvo respuesta, mostrar error
                st.error("No se pudo obtener una respuesta. Por favor, intenta de nuevo.")

        # Forzar la recarga de la aplicación para mostrar los nuevos mensajes
        # Esto limpia el input y actualiza la interfaz
        st.rerun()

    # Footer de la aplicación
    # Agregar línea separadora
    st.markdown("---")
    # Mostrar información del footer usando HTML personalizado
    st.markdown(
        """
        <div style='text-align: center; color: gray; font-size: 12px;'>
            Powered by Azure AI Agent Service | Sika AI Assistant v1.0 con Voz
        </div>
        """,
        # Permitir HTML personalizado en el markdown
        unsafe_allow_html=True
    )


# Verificar si este script se está ejecutando directamente
# __name__ será "__main__" solo cuando se ejecuta el script directamente
if __name__ == "__main__":
    # Llamar a la función principal para iniciar la aplicación Streamlit
    main()

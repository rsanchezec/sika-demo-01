# Importa el módulo 'os' para interactuar con el sistema operativo (variables de entorno, rutas, etc.)
import os

# Importa el cliente de proyectos de Azure AI para gestionar agentes y conversaciones
from azure.ai.projects import AIProjectClient

# Importa las credenciales predeterminadas de Azure para autenticación automática
from azure.identity import DefaultAzureCredential

# Importa las herramientas necesarias: AzureAISearchTool para búsquedas y ConnectionType para tipos de conexión
from azure.ai.projects.models import AzureAISearchTool, ConnectionType

# Importa la función load_dotenv para cargar variables de entorno desde un archivo .env
from dotenv import load_dotenv


# Carga las variables de entorno desde el archivo .env ubicado en el directorio actual
load_dotenv()

# Obtiene la cadena de conexión del proyecto de Azure desde las variables de entorno
project_connection_string = os.getenv("PROJECT_CONNECTION_STRING")

# Obtiene el nombre del modelo de despliegue desde las variables de entorno
model = os.getenv("MODEL_DEPLOYMENT_NAME")

# Obtiene el nombre del índice de búsqueda de Azure AI desde las variables de entorno
index_name = os.getenv("AI_SEARCH_INDEX_NAME")

# Crea una instancia del cliente del proyecto de Azure AI usando la cadena de conexión
# La credencial DefaultAzureCredential maneja la autenticación automáticamente
project_client = AIProjectClient.from_connection_string(
    credential=DefaultAzureCredential(),  # Utiliza credenciales de Azure por defecto
    conn_str=project_connection_string,    # Cadena de conexión al proyecto de Azure
)

# Obtiene la lista de todas las conexiones disponibles en el proyecto
conn_list = project_client.connections.list()

# Inicializa una variable vacía para almacenar el ID de la conexión de Azure AI Search
conn_id = ""

# Itera sobre cada conexión en la lista de conexiones
for conn in conn_list:
    # Verifica si el tipo de conexión es Azure AI Search
    if conn.connection_type == ConnectionType.AZURE_AI_SEARCH:
        # Si encuentra una conexión de tipo Azure AI Search, guarda su ID
        conn_id = conn.id
        # Sale del bucle ya que encontró la conexión deseada
        break

# Imprime el ID de la conexión de Azure AI Search encontrada
print(conn_id)

# Crea una instancia de la herramienta Azure AI Search con el ID de conexión y nombre del índice
ai_search = AzureAISearchTool(index_connection_id=conn_id, index_name=index_name)

# Abre un contexto con el cliente del proyecto para gestionar recursos automáticamente
with project_client:
    # Crea un nuevo agente de IA con las configuraciones especificadas
    
    agent = project_client.agents.create_agent(
        model=model,                                        # Modelo de IA a utilizar
        name="sika-ai-search",                              # Nombre del agente
       instructions=(
            "Eres un asistente técnico especializado en productos de impermeabilización Sika. "
            "Tu conocimiento proviene exclusivamente del contenido indexado en el Azure AI Search conectado a este proyecto. "
            "Debes responder únicamente utilizando la información encontrada en ese índice. "
            "Si la respuesta no se encuentra en la información disponible en el índice, "
            "responde exactamente: 'La información solicitada no se encuentra en los documentos disponibles.' "
            "Nunca inventes, asumas o generes información adicional. "
            "Siempre que sea posible, indica el documento y la sección de donde proviene la información, "
            "por ejemplo: 'Según la hoja técnica correspondiente - Sección Usos'."
        ),                                                  # Instrucciones en para el agente
        tools=ai_search.definitions,                        # Define las herramientas que el agente puede usar
        tool_resources=ai_search.resources,                 # Recursos necesarios para las herramientas
        headers={"x-ms-enable-preview": "true"},            # Habilita características en vista previa
    )

    # Imprime el ID del agente creado
    print(f"Agente creado, ID: {agent.id}")

    # Crea un nuevo hilo de conversación (thread) para interactuar con el agente
    thread = project_client.agents.create_thread()

    # Imprime el ID del hilo de conversación creado
    print(f"Hilo creado, ID: {thread.id}")

    # Crea un mensaje de usuario en el hilo de conversación
    message = project_client.agents.create_message(
        thread_id=thread.id,                                                                                                    # ID del hilo donde se enviará el mensaje
        role="user",                                                                                                            # Rol del mensaje (usuario)
        content="¿Qué modelo de equipo Air-Less se recomienda para la aplicación y cuál es la presión de trabajo sugerida?",    # Contenido del mensaje
    )

    # Imprime el ID del mensaje creado
    print(f"Mensaje creado, ID: {message.id}")

    # Crea y procesa una ejecución del agente para responder al mensaje del usuario
    # Esta operación ejecuta el agente en el hilo especificado y espera hasta que termine
    run = project_client.agents.create_and_process_run(thread_id=thread.id, agent_id=agent.id)

    # Imprime el estado final de la ejecución
    print(f"Ejecución finalizada con estado: {run.status}")

    # Verifica si la ejecución falló
    if run.status == "failed":
        # Si falló, imprime el último error ocurrido
        print(f"Ejecución fallida: {run.last_error}")

    # Elimina el agente creado para liberar recursos
    #project_client.agents.delete_agent(agent.id)

    # Imprime mensaje de confirmación de eliminación
    #print("Agente eliminado")

    # Obtiene todos los mensajes del hilo de conversación (incluye la respuesta del asistente)
    messages = project_client.agents.list_messages(thread_id=thread.id)

    # Imprime todos los mensajes del hilo
    print(f"Mensajes: {messages.data}")
    print("\n")

    # Imprime específicamente la respuesta del asistente (primer mensaje en la lista, que es el más reciente)
    # Accede al contenido de texto del primer mensaje
    print(f"Respuesta del Asistente: {messages.data[0].content[0].text.value}")
    print("\n")

    # Extrae el contenido completo del primer mensaje de la lista
    content = messages['data'][0]['content'][0]

    # Verifica si hay anotaciones disponibles antes de intentar acceder a ellas
    if content['text']['annotations']:
        # Obtiene la URL de citación de la primera anotación del texto
        # Esta URL apunta al documento fuente usado por el asistente para generar la respuesta
        url_citation = content['text']['annotations'][0]['url_citation']['url']

        # Imprime la URL de citación del documento fuente
        print(f"URL de citación: {url_citation}")
    else:
        # Si no hay anotaciones, informa al usuario
        print("No se encontraron citaciones en la respuesta del asistente.")
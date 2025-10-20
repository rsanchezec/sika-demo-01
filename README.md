# Sika AI Assistant - Docker

Aplicación Streamlit con asistente de IA basado en Azure AI Projects y reconocimiento de voz.

## Descripción

Este proyecto implementa un asistente de IA especializado en productos de impermeabilización Sika, utilizando:
- **Azure AI Projects** para gestión de agentes
- **Azure AI Search** para búsqueda indexada
- **Streamlit** para la interfaz web
- **Reconocimiento de voz** para entrada por audio

## Requisitos Previos

- Docker Desktop instalado y corriendo
- Archivo `.env` configurado con credenciales de Azure
- Puerto 8501 disponible

## Variables de Entorno Necesarias

El archivo `.env` debe contener:

```env
PROJECT_CONNECTION_STRING="..."
MODEL_DEPLOYMENT_NAME="..."
AI_SEARCH_INDEX_NAME="..."
AZURE_AGENT_ID="..."
AZURE_SEARCH_ENDPOINT="..."
AZURE_TENANT_ID="..."
AZURE_CLIENT_ID="..."
AZURE_CLIENT_SECRET="..."
```

---

## 📦 1. CONSTRUIR LA IMAGEN

### Construir imagen (con caché)
```bash
docker build -t sika-ai-assistant .
```

### Construir desde cero (sin caché)
```bash
docker build --no-cache -t sika-ai-assistant .
```

---

## 🚀 2. LANZAR LA APLICACIÓN

### Ejecutar en background con nombre
```bash
docker run -d --name sika-app -p 8501:8501 sika-ai-assistant
```

### Ejecutar con reinicio automático
```bash
docker run -d --name sika-app --restart=unless-stopped -p 8501:8501 sika-ai-assistant
```

### Ejecutar en primer plano (ver logs directamente)
```bash
docker run -p 8501:8501 sika-ai-assistant
```

**Acceder a la aplicación:** http://localhost:8501

---

## 🗑️ 3. BORRAR CONTENEDOR Y/O IMAGEN

### Detener contenedor
```bash
docker stop sika-app
```

### Eliminar contenedor
```bash
docker rm sika-app
```

### Detener y eliminar en un solo comando
```bash
docker stop sika-app && docker rm sika-app
```

### Eliminar imagen
```bash
docker rmi sika-ai-assistant
```

### Borrar todo (contenedor + imagen)
```bash
docker stop sika-app && docker rm sika-app && docker rmi sika-ai-assistant
```

---

## 🔄 4. REINICIAR / DETENER / INICIAR

### Reiniciar contenedor
```bash
docker restart sika-app
```

### Detener contenedor
```bash
docker stop sika-app
```

### Iniciar contenedor detenido
```bash
docker start sika-app
```

---

## 📋 5. VER INFORMACIÓN

### Ver contenedores en ejecución
```bash
docker ps
```

### Ver todos los contenedores (incluidos detenidos)
```bash
docker ps -a
```

### Ver todas las imágenes
```bash
docker images
```

### Ver logs del contenedor
```bash
docker logs sika-app
```

### Ver logs en tiempo real
```bash
docker logs -f sika-app
```

### Ver últimas 50 líneas de logs
```bash
docker logs sika-app --tail 50
```

### Ver recursos consumidos (CPU, RAM)
```bash
docker stats sika-app
```

---

## 🔍 6. INSPECCIONAR EL CONTENEDOR

### Entrar al contenedor (shell interactivo)
```bash
docker exec -it sika-app sh
```

### Ver archivos dentro del contenedor
```bash
docker exec sika-app ls -la /app
```

### Ver archivo .env dentro del contenedor
```bash
docker exec sika-app cat /app/.env
```

### Ver información completa del contenedor
```bash
docker inspect sika-app
```

---

## 🌐 7. PUBLICAR EN DOCKER HUB

### Paso 1: Login en Docker Hub
```bash
docker login
```

### Paso 2: Etiquetar la imagen
```bash
docker tag sika-ai-assistant <tu-usuario>/sika-ai-assistant:latest
```

Ejemplo:
```bash
docker tag sika-ai-assistant juanperez/sika-ai-assistant:latest
```

### Paso 3: Publicar la imagen
```bash
docker push <tu-usuario>/sika-ai-assistant:latest
```

### Paso 4: Descargar imagen desde Docker Hub (en otra máquina)
```bash
docker pull <tu-usuario>/sika-ai-assistant:latest
```

### Paso 5: Ejecutar imagen descargada
```bash
docker run -d --name sika-app -p 8501:8501 <tu-usuario>/sika-ai-assistant:latest
```

---

## 🧹 8. LIMPIEZA GENERAL DE DOCKER

### Eliminar contenedores detenidos
```bash
docker container prune
```

### Eliminar imágenes sin usar
```bash
docker image prune
```

### Eliminar todo lo que no esté en uso (¡cuidado!)
```bash
docker system prune -a
```

### Ver espacio usado por Docker
```bash
docker system df
```

---

## 🔄 9. WORKFLOW COMPLETO: ACTUALIZAR LA APP

Cuando hagas cambios en el código y quieras reconstruir:

```bash
# 1. Detener y eliminar contenedor actual
docker stop sika-app && docker rm sika-app

# 2. Eliminar imagen vieja
docker rmi sika-ai-assistant

# 3. Reconstruir imagen con cambios nuevos
docker build --no-cache -t sika-ai-assistant .

# 4. Lanzar nuevo contenedor
docker run -d --name sika-app -p 8501:8501 sika-ai-assistant

# 5. Ver logs para verificar
docker logs -f sika-app
```

---

## 📝 10. COMANDOS ÚTILES ADICIONALES

### Copiar archivo desde el contenedor a tu PC
```bash
docker cp sika-app:/app/.env ./env-backup.txt
```

### Copiar archivo hacia el contenedor
```bash
docker cp archivo.txt sika-app:/app/
```

### Ver puertos mapeados
```bash
docker port sika-app
```

### Ver procesos corriendo dentro del contenedor
```bash
docker top sika-app
```

---

## ⚠️ ADVERTENCIA DE SEGURIDAD

**IMPORTANTE:** Esta imagen Docker contiene credenciales sensibles de Azure en el archivo `.env`:
- `AZURE_TENANT_ID`
- `AZURE_CLIENT_ID`
- `AZURE_CLIENT_SECRET`
- `PROJECT_CONNECTION_STRING`

### Recomendaciones:

1. **NO publiques esta imagen como pública** en Docker Hub
2. Si necesitas compartir la imagen:
   - Mantenla como **privada** en Docker Hub
   - O mejor aún, pasa las credenciales como variables de entorno al ejecutar:

   ```bash
   docker run -d --name sika-app -p 8501:8501 \
     -e PROJECT_CONNECTION_STRING="..." \
     -e AZURE_TENANT_ID="..." \
     -e AZURE_CLIENT_ID="..." \
     -e AZURE_CLIENT_SECRET="..." \
     sika-ai-assistant
   ```

3. **No subas el archivo `.env`** a repositorios Git públicos
4. Agrega `.env` a tu `.gitignore`

---

## 🛠️ Permisos de Azure Requeridos

El Service Principal necesita los siguientes roles en el workspace de Azure ML:

- **Azure AI Account Owner**
- **Azure AI Administrator**
- **Azure AI Developer**

O alternativamente:
- **Contributor** a nivel de Resource Group

---

## 📁 Estructura del Proyecto

```
.
├── Dockerfile              # Definición de la imagen Docker
├── .dockerignore          # Archivos excluidos de la imagen
├── .env                   # Variables de entorno (NO subir a Git)
├── requirements.txt       # Dependencias Python
├── packages.txt          # Dependencias del sistema
├── app.py                # Aplicación Streamlit principal
├── agent.py              # Script de creación de agente
└── README.md             # Este archivo
```

---

## 🐛 Troubleshooting

### Error: "No se pudo verificar el agente"
- Verifica que el Service Principal tenga los permisos correctos en Azure
- Espera 2-3 minutos después de asignar permisos para que se propaguen
- Reinicia el contenedor: `docker restart sika-app`

### Error: "Port 8501 already in use"
- Detén otros contenedores usando el puerto: `docker stop $(docker ps -q --filter publish=8501)`
- O usa otro puerto: `docker run -p 8502:8501 sika-ai-assistant`

### Error: "Docker daemon not running"
- Inicia Docker Desktop
- Espera a que el ícono esté verde en la bandeja del sistema

---

## 📞 Soporte

Para problemas o preguntas sobre:
- **Docker:** Consulta la [documentación oficial de Docker](https://docs.docker.com/)
- **Azure AI:** Consulta la [documentación de Azure AI](https://learn.microsoft.com/azure/ai-services/)
- **Streamlit:** Consulta la [documentación de Streamlit](https://docs.streamlit.io/)

---

## 📝 Licencia

Este proyecto es propiedad de Axxon Consulting S.A.

---

**Powered by Azure AI Agent Service | Sika AI Assistant v1.0**

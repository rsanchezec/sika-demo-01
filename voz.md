# Análisis Técnico: Implementación de Conversación por Voz Continua

**Proyecto:** Sika AI Assistant - Módulo de Interacción Vocal
**Fecha:** Octubre 2025
**Autor:** Equipo Técnico Sika

---

## Resumen Ejecutivo

Este documento evalúa las opciones disponibles para implementar un sistema de conversación continua por voz en el asistente Sika AI, similar a la experiencia de ChatGPT Voice. Se analizan cuatro alternativas principales, considerando factores técnicos, económicos y de complejidad.

---

## Contexto Actual

La aplicación actual (`appvoz.py`) implementa:
- Grabación de voz mediante componente `audio-recorder-streamlit`
- Transcripción con Google Speech Recognition (gratuito)
- Síntesis de voz con gTTS (gratuito)
- Interacción basada en botones: grabar → transcribir → enviar → recibir respuesta en audio

**Limitación principal:** Requiere intervención manual del usuario en cada paso. No hay flujo conversacional continuo.

---

## Opciones de Implementación

### Opción 1: Modo Push-to-Talk Continuo (Streamlit)

**Descripción:**
Implementación de bucle conversacional dentro de Streamlit donde un único botón activa/desactiva el modo de conversación continua. El sistema alterna automáticamente entre escucha y respuesta.

**Arquitectura:**
```
Usuario presiona "Iniciar Conversación"
    ↓
[BUCLE]
    Escuchar (con timeout de silencio)
    → Transcribir
    → Enviar a LLM
    → Recibir respuesta
    → Sintetizar audio
    → Reproducir
    → Volver a escuchar
[/BUCLE]
    ↓
Usuario presiona "Detener Conversación"
```

**Ventajas:**
- Mantiene el stack actual (Streamlit)
- No requiere reescritura significativa
- Reutiliza infraestructura Azure existente

**Limitaciones:**
- Streamlit se recarga en cada interacción (problema de estado)
- Detección de fin de habla rudimentaria (timeouts fijos)
- Experiencia de usuario subóptima en conversaciones largas
- Problemas de latencia acumulada

**Complejidad:** Media
**Tiempo de desarrollo:** 4-6 horas
**Costo adicional:** Ninguno (usa servicios actuales)

---

### Opción 2: Modo Walkie-Talkie Mejorado

**Descripción:**
Simplificación de la interacción actual donde mantener presionado un botón graba audio, y al soltar, automáticamente transcribe, procesa y reproduce la respuesta.

**Flujo:**
```
Mantener presionado → Grabar
Soltar → Procesar automáticamente → Responder con voz
```

**Ventajas:**
- Implementación trivial (1-2 horas)
- Control explícito del usuario sobre turnos de conversación
- Sin ambigüedades en detección de habla
- Funciona perfectamente en Streamlit

**Limitaciones:**
- Menos natural que conversación fluida
- Requiere interacción física constante
- No es manos libres

**Complejidad:** Baja
**Tiempo de desarrollo:** 1-2 horas
**Costo adicional:** Ninguno

---

### Opción 3: Aplicación Web Standalone

**Descripción:**
Desarrollo de aplicación fuera de Streamlit utilizando Flask/FastAPI con frontend JavaScript. Implementa WebSockets para comunicación bidireccional en tiempo real y WebRTC para captura de audio.

**Stack tecnológico:**
- Backend: FastAPI + WebSockets
- Frontend: JavaScript/React + Web Audio API
- VAD (Voice Activity Detection): Librería como `webrtcvad` o `silero-vad`
- Azure AI para procesamiento de mensajes

**Ventajas:**
- Conversación natural sin recargas
- Detección automática de silencios mediante VAD
- Streaming de audio en tiempo real
- Control total sobre UX/UI
- Experiencia comparable a ChatGPT Voice

**Limitaciones:**
- Requiere reescribir completamente la interfaz
- Mayor mantenimiento (dos codebases)
- Complejidad en deployment (HTTPS obligatorio para micrófono)
- Testing más complejo

**Complejidad:** Alta
**Tiempo de desarrollo:** 8-12 horas (MVP), 2-3 días (producción)
**Costo adicional:** Potencial necesidad de hosting especializado con soporte WebSockets

---

### Opción 4: Integración Azure Speech Services (RECOMENDADA)

**Descripción:**
Migración de `speech_recognition` y `gTTS` a Azure Speech SDK. Aprovecha la infraestructura Azure existente del proyecto para obtener servicios de voz de grado empresarial.

**Servicios Azure utilizados:**
- **Azure Speech-to-Text:** Transcripción en tiempo real con detección automática de fin de habla
- **Azure Text-to-Speech:** Síntesis neuronal con voces naturales en español
- **Azure AI Agent Service:** Ya implementado

**Implementación técnica:**

1. **Speech-to-Text:**
   - Reconocimiento continuo con `speech_sdk.SpeechRecognizer`
   - Configuración de detección de silencio personalizable
   - Soporte para 10+ variantes de español (España, México, Argentina, etc.)

2. **Text-to-Speech:**
   - Voces neuronales: `es-ES-AlvaroNeural`, `es-MX-DaliaNeural`, etc.
   - Ajuste de velocidad, tono y volumen
   - SSML para control fino de pronunciación

3. **Modo Conversacional:**
   ```python
   iniciar_modo_conversacion()
       while modo_activo:
           audio = capturar_con_azure_stt()
           respuesta = enviar_a_azure_ai_agent(audio)
           reproducir_con_azure_tts(respuesta)
   ```

**Ventajas:**
- Calidad superior en transcripción (95%+ precisión español)
- Voces naturales con entonación realista
- Latencia reducida (<800ms round-trip)
- Detección inteligente de fin de habla
- Integración nativa con stack Azure existente
- Escalabilidad empresarial

**Limitaciones:**
- Requiere credenciales adicionales de Azure Speech
- Costos asociados (ver sección de costos)
- Mayor consumo de ancho de banda
- Dependencia de conectividad a internet

**Complejidad:** Media
**Tiempo de desarrollo:** 3-4 horas (incluyendo pruebas)
**Costo mensual estimado:** Ver tabla de costos

---

## Análisis de Costos

### Azure Speech Services (Opción 4)

**Speech-to-Text (Standard):**
- Precio: $1.00 USD por hora de audio
- Free tier: 5 horas/mes gratis
- Ejemplo: 100 conversaciones/mes × 3 min promedio = 5 horas → **Gratis**
- Excedente: $1/hora adicional

**Text-to-Speech (Neural):**
- Precio: $16.00 USD por millón de caracteres
- Free tier: 500,000 caracteres/mes gratis
- Ejemplo: 100 respuestas/mes × 500 caracteres promedio = 50,000 chars → **Gratis**
- Excedente: ~$0.80 por 50,000 caracteres adicionales

**Estimación uso moderado (500 conversaciones/mes):**
- STT: 25 horas → $20/mes (5 horas gratis + 20 horas × $1)
- TTS: 250,000 chars → Gratis (dentro del tier gratuito)
- **Total estimado:** $20/mes

**Estimación uso intensivo (2000 conversaciones/mes):**
- STT: 100 horas → $95/mes
- TTS: 1 millón chars → $0-8/mes
- **Total estimado:** $95-103/mes

### Otras opciones:

- **Opción 1-2:** Sin costos adicionales (usa servicios gratuitos actuales)
- **Opción 3:** Hosting especializado: $10-50/mes según proveedor

---

## Comparativa Técnica

| Criterio | Opción 1 | Opción 2 | Opción 3 | Opción 4 |
|----------|----------|----------|----------|----------|
| **Naturalidad conversación** | Media | Baja | Alta | Alta |
| **Calidad audio** | Media | Media | Alta | Muy Alta |
| **Precisión transcripción** | 80% | 80% | 85% | 95%+ |
| **Latencia promedio** | 3-4s | 2-3s | 1-2s | <1s |
| **Complejidad desarrollo** | Media | Baja | Alta | Media |
| **Mantenimiento** | Bajo | Bajo | Alto | Bajo |
| **Escalabilidad** | Limitada | Limitada | Alta | Muy Alta |
| **Experiencia manos libres** | Parcial | No | Sí | Sí |

---

## Recomendación

**Se recomienda Opción 4: Azure Speech Services**

**Justificación:**
1. **Balance óptimo:** Complejidad media con resultados de alta calidad
2. **Sinergia con infraestructura:** Ya se usa Azure AI Agent Service
3. **Viabilidad económica:** Dentro del free tier para uso moderado
4. **Tiempo de implementación:** 3-4 horas versus 2-3 días de Opción 3
5. **Mantenimiento reducido:** SDK oficial bien documentado y estable
6. **Escalabilidad:** Preparado para crecimiento sin cambios arquitectónicos

**Consideración alternativa:**
Si el presupuesto de Azure es una restricción crítica, implementar **Opción 2** (Walkie-Talkie) como solución temporal, con migración futura a Opción 4 cuando se justifique el ROI.

---

## Requisitos para Implementación (Opción 4)

### Configuración Azure:

1. Crear recurso "Speech Services" en Azure Portal
2. Obtener credenciales:
   - `SPEECH_KEY`
   - `SPEECH_REGION` (ejemplo: eastus, westeurope)

### Dependencias Python:

```
azure-cognitiveservices-speech==1.40.0
```

### Variables de entorno (.env):

```bash
# Existentes
PROJECT_CONNECTION_STRING=...
AZURE_AGENT_ID=...
MODEL_DEPLOYMENT_NAME=...

# Nuevas
SPEECH_KEY=tu_speech_key_aqui
SPEECH_REGION=eastus
SPEECH_VOICE_NAME=es-ES-AlvaroNeural  # Opcional, por defecto
```

### Cambios en código:

- Crear `appvozcontinua.py` basado en `appvoz.py`
- Reemplazar `speech_recognition` por Azure Speech SDK
- Reemplazar `gTTS` por Azure TTS
- Implementar bucle conversacional con botón toggle

---

## Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Exceder free tier de Azure | Media | Medio | Implementar monitoreo de uso, alertas a 80% del límite |
| Latencia de red variable | Media | Medio | Implementar timeout y fallback a modo texto |
| Problemas de audio del usuario | Alta | Bajo | Proveer modo texto alternativo siempre disponible |
| Costos inesperados | Baja | Alto | Establecer límites de gasto en Azure, revisar billing semanalmente |

---

## Próximos Pasos

Si se aprueba la implementación de Opción 4:

1. **Configuración (30 min):**
   - Provisionar Azure Speech Services
   - Configurar variables de entorno
   - Instalar dependencias

2. **Desarrollo (2-3 horas):**
   - Crear `appvozcontinua.py`
   - Implementar integración Azure STT/TTS
   - Desarrollar bucle conversacional

3. **Testing (1 hora):**
   - Pruebas de transcripción con diferentes acentos
   - Validación de latencia
   - Test de manejo de errores

4. **Documentación (30 min):**
   - Actualizar README con instrucciones de uso
   - Documentar configuración Azure
   - Crear guía de troubleshooting

**Tiempo total estimado:** 4 horas

---

## Contacto

Para dudas técnicas sobre esta implementación, contactar al equipo de desarrollo.

**Última actualización:** 20 de octubre, 2025

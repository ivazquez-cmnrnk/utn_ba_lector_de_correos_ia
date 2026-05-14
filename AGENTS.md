# Arquitectura de Agentes: Sistema de Autorespuesta de Correos

Este documento describe la arquitectura lógica de nuestro sistema. Aunque actualmente el código está implementado de forma lineal en un único script (`leer_correos.py`), conceptualmente el flujo de trabajo representa una arquitectura multi-agente donde cada parte tiene responsabilidades claramente definidas.

## 1. Agente de Recepción (Email Reader Agent)
*   **Rol:** Monitor y Extractor.
*   **Responsabilidades:** 
    * Conectarse de forma segura a la bandeja de entrada vía Gmail API.
    * Identificar y recuperar los mensajes que necesitan atención (filtrando por `is:unread`).
    * Analizar la estructura compleja del correo y extraer el texto limpio del cuerpo (decodificación Base64), descartando el formato innecesario.
*   **Estado Actual:** Implementado usando la librería de Google API y funciones de parseo manual en Python.

## 2. Agente de Contexto (Knowledge Base Agent)
*   **Rol:** Fuente de Verdad.
*   **Responsabilidades:**
    * Mantener y suministrar las directrices y datos oficiales del negocio (precios, horarios, fechas).
    * Proveer esta información como contexto "duro" para restringir a la IA y evitar alucinaciones.
*   **Estado Actual:** Implementado como una lectura en memoria de un archivo estático (`knowledge.json`).

## 3. Agente Analista y Redactor (LLM Agent)
*   **Rol:** Cerebro de Decisión y Comunicación.
*   **Responsabilidades:**
    * **Evaluación/Clasificación:** Comparar la intención del correo entrante con la base de conocimientos para decidir si el sistema puede manejarlo, o clasificarlo como "IRRELEVANTE".
    * **Generación (Drafting):** Si es manejable, redactar una respuesta profesional y amable al cliente, basándose **estrictamente** en la información del Agente de Contexto.
*   **Estado Actual:** Implementado usando un prompt estructurado enviado al modelo `llama3:8b` mediante Ollama ejecutado de manera local.

---

## 🚀 Posibles Futuros Agentes (Roadmap)

*   **Agente de Envío (Dispatcher Agent):** Encargado de tomar el borrador aprobado por el LLM y despacharlo automáticamente respondiendo al hilo original del correo usando la API de Gmail.
*   **Agente RAG (Retrieval Agent):** En caso de que `knowledge.json` crezca mucho, este agente buscaría solo los fragmentos relevantes usando bases de datos vectoriales en lugar de inyectar todo el archivo.

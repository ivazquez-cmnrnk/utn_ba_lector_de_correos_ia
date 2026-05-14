import os.path
import base64
import json
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Este permiso es SOLO DE LECTURA. Es el más seguro para empezar.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_email_body(payload):
    """Extrae el texto del cuerpo del correo a partir del payload."""
    body = ""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data', '')
                if data:
                    body += base64.urlsafe_b64decode(data).decode('utf-8')
            elif 'parts' in part:
                # Búsqueda recursiva para correos más anidados
                body += get_email_body(part)
    elif payload.get('mimeType') == 'text/plain':
        data = payload['body'].get('data', '')
        if data:
            body += base64.urlsafe_b64decode(data).decode('utf-8')
    return body

def query_ollama(email_text, knowledge_base):
    """Consulta a Ollama localmente para analizar el correo contra la base de conocimientos."""
    url = "http://localhost:11434/api/generate"
    
    prompt = f"""
Eres un asistente experto de atención al cliente. Tienes la siguiente base de conocimientos en formato JSON:
{json.dumps(knowledge_base, indent=2, ensure_ascii=False)}

Un usuario ha enviado el siguiente correo electrónico:
---
{email_text}
---

Tarea:
1. Compara el contenido del correo del usuario con la base de conocimientos proporcionada.
2. Si el tema del correo está respondido o relacionado directamente con la información de la base de conocimientos, genera un borrador de respuesta directo, amable y profesional para el usuario, basándote ÚNICAMENTE en la base de conocimientos.
3. Si el correo NO tiene relación con la base de conocimientos o hace una pregunta que no está cubierta allí, responde ÚNICAMENTE con la palabra "IRRELEVANTE".

Respuesta:
"""

    payload = {
        "model": "llama3:8b",
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json().get('response', '')
    except Exception as e:
        return f"Error conectando con Ollama: {e}"

def main():
    # Cargar base de conocimientos
    try:
        with open('knowledge.json', 'r', encoding='utf-8') as f:
            knowledge_base = json.load(f)
    except FileNotFoundError:
        print("Error: No se encontró el archivo 'knowledge.json'")
        return
    except json.JSONDecodeError:
        print("Error: 'knowledge.json' no es un JSON válido.")
        return

    creds = None
    
    # El archivo token.json guarda tu sesión iniciada. Si no existe, se creará.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        
    # Si no hay credenciales, abrimos el navegador para iniciar sesión
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
            
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    try:
        # Nos conectamos a la API
        service = build('gmail', 'v1', credentials=creds)
        
        # Solicitamos solo el ÚLTIMO correo (1) y que esté NO LEÍDO
        results = service.users().messages().list(
            userId='me', 
            q='is:unread', 
            maxResults=1
        ).execute()
        
        messages = results.get('messages', [])

        if not messages:
            print('No se encontraron correos no leídos.')
            return

        print('--- Procesando el último correo no leído ---')
        for msg in messages:
            # Obtenemos los detalles de cada mensaje con format='full' para tener el cuerpo
            message = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
            headers = message['payload']['headers']
            
            # Buscamos el asunto (Subject) y el remitente en los metadatos
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'Sin Asunto')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Desconocido')
            
            # Obtenemos el texto del cuerpo del mensaje
            email_body = get_email_body(message['payload'])
            
            print(f"De: {sender}")
            print(f"Asunto: {subject}")
            print("\nCuerpo original:")
            print("-" * 30)
            print(email_body.strip())
            print("-" * 30)
            
            print("\nGenerando respuesta con Llama 3 (Ollama)...")
            
            ai_response = query_ollama(email_body, knowledge_base)
            
            print("\n--- RESPUESTA GENERADA ---")
            print(ai_response)
            print("-" * 30)

    except Exception as error:
        print(f'Ocurrió un error: {error}')

if __name__ == '__main__':
    main()

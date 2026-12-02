"""Optional Gemini adapter. No credentials or user text are logged here."""
import os


class AIUnavailable(RuntimeError):
    pass


def configured():
    return bool(os.getenv('GEMINI_API_KEY', '').strip() and os.getenv('GEMINI_MODEL', '').strip())


def generate(prompt, *, json_output=False):
    if not configured():
        raise AIUnavailable('Gemini não configurado no servidor.')
    try:
        from google import genai
        from google.genai import types
        with genai.Client(api_key=os.environ['GEMINI_API_KEY'].strip(),
                          http_options=types.HttpOptions(timeout=30000)) as client:
            result = client.models.generate_content(
                model=os.environ['GEMINI_MODEL'].strip(),
                contents=prompt,
                config=types.GenerateContentConfig(max_output_tokens=2200 if json_output else 1600,
                    **({'response_mime_type':'application/json'} if json_output else {})))
            text = (result.text or '').strip()
        if not text:
            raise AIUnavailable('O serviço não retornou conteúdo.')
        return text[:12000]
    except AIUnavailable:
        raise
    except Exception as exc:
        raise AIUnavailable('Serviço de IA indisponível. Tente novamente ou use o modo local.') from exc

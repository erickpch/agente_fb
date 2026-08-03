"""Fabrica de proveedores de IA: elige el adaptador segun ai_config['provider']."""


def get_provider(ai_config):
    provider = ai_config["provider"]
    api_key = ai_config["api_key"]
    model = ai_config["model"]

    if provider == "openai":
        from .openai_provider import OpenAIProvider
        return OpenAIProvider(api_key, model)
    if provider == "gemini":
        from .gemini_provider import GeminiProvider
        return GeminiProvider(api_key, model)
    if provider == "anthropic":
        from .anthropic_provider import AnthropicProvider
        return AnthropicProvider(api_key, model)

    raise ValueError(f"Proveedor de IA no soportado: {provider}")

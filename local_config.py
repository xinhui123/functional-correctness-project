"""Read local credentials without executing config code or printing secrets."""
import configparser
import os
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent / 'openai.local.config'


def get_openai_api_key(config_path=CONFIG_PATH):
    key = os.environ.get('OPENAI_API_KEY', '').strip()
    if key:
        return key
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(config_path, encoding='utf-8-sig')
        key = parser.get('openai', 'api_key', fallback='').strip()
    except (configparser.Error, OSError, UnicodeError):
        raise RuntimeError('Cannot parse local config. Use INI sections and unquoted api_key values.') from None
    if key:
        return key
    raise RuntimeError(f'Add your API key under [openai] api_key in {config_path}, or set OPENAI_API_KEY.')


def get_openrouter_api_key(config_path=CONFIG_PATH):
    """OpenRouter credentials are separate from direct OpenAI credentials."""
    key = os.environ.get('OPENROUTER_API_KEY', '').strip()
    if key:
        return key
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(config_path, encoding='utf-8-sig')
        key = parser.get('openrouter', 'api_key', fallback='').strip()
    except (configparser.Error, OSError, UnicodeError):
        raise RuntimeError('Cannot parse local config. Use INI sections and unquoted api_key values.') from None
    if key:
        return key
    raise RuntimeError(f'Add your key under [openrouter] api_key in {config_path}, or set OPENROUTER_API_KEY.')

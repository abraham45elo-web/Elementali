# -*- coding: utf-8 -*-
"""
JARVIS Configuration Validator
Valida y verifica la integridad de la configuración antes de iniciar JARVIS.
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Tuple, List
import urllib.request
import socket

# ─────────────────────────────────────────────────────────────────────────────
# LOGGING SETUP
# ─────────────────────────────────────────────────────────────────────────────

def setup_logging():
    """Configura el sistema de logging."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('jarvis_config_validation.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN POR DEFECTO
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "ai_provider": "openrouter",  # 'gemini', 'openrouter', 'ollama'
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_model": "llama3",
    "openrouter_api_key": "",
    "openrouter_model": "google/gemini-2.5-flash",
    "gemini_api_key": "",
    "os_system": "windows",
    "camera_index": 0,
    "mic_device": 0,
    "spk_device": 0,
    "chrome_google_profile": "Default",
    "chrome_exe_path": "",  # Auto-detectado
    "timezone": "UTC",  # Auto-detectado
    "language": "es-ES",
    "thinking_sound": True,
    "jarvis_voice": "Charon",
    "spotify_client_id": "",
    "spotify_client_secret": "",
    "spotify_redirect_uri": "http://127.0.0.1:8888/callback",
    "tmdb_api_key": "",
    "jarvis_theme": "gold",
    "gpu_acceleration": False,
    "internet_enabled": True
}

# ─────────────────────────────────────────────────────────────────────────────
# VALIDADORES POR CAMPO
# ─────────────────────────────────────────────────────────────────────────────

class ConfigValidator:
    """Valida la configuración de JARVIS."""
    
    def __init__(self, config_path: str = "config/api_keys.json"):
        self.config_path = Path(config_path)
        self.config = {}
        self.errors = []
        self.warnings = []
    
    def load_config(self) -> bool:
        """Carga el archivo de configuración."""
        if not self.config_path.exists():
            logger.error(f"❌ Archivo de configuración no encontrado: {self.config_path}")
            self.errors.append(f"Archivo no encontrado: {self.config_path}")
            return False
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            logger.info(f"✅ Configuración cargada: {self.config_path}")
            return True
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON inválido en {self.config_path}: {e}")
            self.errors.append(f"JSON inválido: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"❌ Error al cargar configuración: {e}")
            self.errors.append(f"Error al leer archivo: {str(e)}")
            return False
    
    def validate_ai_provider(self) -> bool:
        """Valida que el proveedor de IA esté configurado correctamente."""
        provider = self.config.get("ai_provider", "").lower()
        
        if provider not in ["gemini", "openrouter", "ollama"]:
            self.errors.append(f"Proveedor de IA inválido: {provider}")
            return False
        
        logger.info(f"ℹ️  Proveedor de IA: {provider}")
        
        # Validar según el proveedor
        if provider == "gemini":
            return self._validate_gemini()
        elif provider == "openrouter":
            return self._validate_openrouter()
        elif provider == "ollama":
            return self._validate_ollama()
        
        return True
    
    def _validate_gemini(self) -> bool:
        """Valida configuración de Gemini."""
        api_key = self.config.get("gemini_api_key", "").strip()
        
        if not api_key:
            self.errors.append(
                "❌ GEMINI_API_KEY vacía. "
                "Obtén una en: https://ai.google.dev/pricing"
            )
            return False
        
        if len(api_key) < 20:
            self.errors.append("❌ GEMINI_API_KEY parece inválida (muy corta)")
            return False
        
        logger.info("✅ Gemini API Key validada (formato correcto)")
        return True
    
    def _validate_openrouter(self) -> bool:
        """Valida configuración de OpenRouter."""
        api_key = self.config.get("openrouter_api_key", "").strip()
        model = self.config.get("openrouter_model", "").strip()
        
        if not api_key:
            self.errors.append(
                "❌ OPENROUTER_API_KEY vacía. "
                "Obtén una en: https://openrouter.ai"
            )
            return False
        
        if len(api_key) < 20:
            self.errors.append("❌ OPENROUTER_API_KEY parece inválida")
            return False
        
        if not model:
            self.errors.append("❌ Modelo de OpenRouter no especificado")
            return False
        
        logger.info(f"✅ OpenRouter configurado con modelo: {model}")
        return True
    
    def _validate_ollama(self) -> bool:
        """Valida conexión con Ollama local."""
        url = self.config.get("ollama_url", "").strip()
        model = self.config.get("ollama_model", "").strip()
        
        if not url:
            self.errors.append("❌ URL de Ollama no configurada")
            return False
        
        if not model:
            self.errors.append("❌ Modelo de Ollama no especificado")
            return False
        
        # Intentar conectar a Ollama
        try:
            socket.setdefaulttimeout(3)
            logger.info(f"🔍 Verificando conexión con Ollama en {url}...")
            
            with urllib.request.urlopen(f"{url}/api/tags", timeout=3) as response:
                if response.status == 200:
                    logger.info("✅ Ollama está accesible")
                    return True
        except (urllib.error.URLError, socket.timeout):
            self.warnings.append(
                f"⚠️  No se puede conectar a Ollama en {url}. "
                "Asegúrate de que Ollama esté corriendo."
            )
            return True  # No es error fatal, puede conectarse después
        except Exception as e:
            self.warnings.append(f"⚠️  Error verificando Ollama: {e}")
            return True
    
    def validate_chrome_path(self) -> bool:
        """Valida que Chrome esté disponible en el sistema."""
        chrome_path = self.config.get("chrome_exe_path", "").strip()
        
        # Si no está configurado, intentar auto-detectarlo
        if not chrome_path:
            chrome_path = self._find_chrome()
            if chrome_path:
                self.config["chrome_exe_path"] = chrome_path
                logger.info(f"✅ Chrome auto-detectado: {chrome_path}")
                return True
            else:
                self.warnings.append(
                    "⚠️  No se encontró Chrome automáticamente. "
                    "Configura 'chrome_exe_path' manualmente."
                )
                return True  # No es fatal
        
        # Validar que la ruta existe
        if not os.path.exists(chrome_path):
            self.warnings.append(f"⚠️  Ruta de Chrome no encontrada: {chrome_path}")
            # Intentar auto-detectar
            auto_chrome = self._find_chrome()
            if auto_chrome:
                self.config["chrome_exe_path"] = auto_chrome
                logger.info(f"✅ Chrome re-detectado: {auto_chrome}")
                return True
            return True  # No es fatal
        
        logger.info(f"✅ Chrome encontrado: {chrome_path}")
        return True
    
    @staticmethod
    def _find_chrome() -> str:
        """Intenta encontrar Chrome automáticamente en Windows."""
        possible_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            r"C:\Program Files\Chromium\Application\chrome.exe",
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return ""
    
    def validate_timezone(self) -> bool:
        """Valida que el timezone sea válido."""
        try:
            import pytz
        except ImportError:
            self.warnings.append("⚠️  pytz no está instalado, saltando validación de timezone")
            return True
        
        timezone = self.config.get("timezone", "").strip()
        
        if not timezone:
            # Auto-detectar
            try:
                from datetime import datetime
                import time
                tz_name = time.tzname[0]
                self.config["timezone"] = "UTC"
                logger.info("✅ Timezone auto-configurado a UTC")
                return True
            except:
                self.config["timezone"] = "UTC"
                return True
        
        try:
            pytz.timezone(timezone)
            logger.info(f"✅ Timezone válido: {timezone}")
            return True
        except pytz.exceptions.UnknownTimeZoneError:
            self.warnings.append(f"⚠️  Timezone desconocido: {timezone}. Usando UTC.")
            self.config["timezone"] = "UTC"
            return True
    
    def validate_audio_devices(self) -> bool:
        """Valida que los dispositivos de audio existan (validación básica)."""
        try:
            import sounddevice
        except ImportError:
            self.warnings.append("⚠️  sounddevice no instalado, saltando validación de audio")
            return True
        
        mic_device = self.config.get("mic_device", 0)
        spk_device = self.config.get("spk_device", 0)
        
        try:
            devices = sounddevice.query_devices()
            num_devices = len(devices)
            
            if mic_device >= num_devices:
                self.warnings.append(
                    f"⚠️  Dispositivo de micrófono {mic_device} no encontrado. "
                    f"Disponibles: {num_devices}"
                )
                self.config["mic_device"] = 0
            
            if spk_device >= num_devices:
                self.warnings.append(
                    f"⚠️  Dispositivo de altavoz {spk_device} no encontrado. "
                    f"Disponibles: {num_devices}"
                )
                self.config["spk_device"] = 0
            
            logger.info(f"✅ Dispositivos de audio validados ({num_devices} disponibles)")
            return True
        except Exception as e:
            self.warnings.append(f"⚠️  Error validando dispositivos de audio: {e}")
            return True
    
    def validate_api_keys_optional(self) -> bool:
        """Valida que al menos haya un proveedor de IA configurado."""
        provider = self.config.get("ai_provider", "").lower()
        
        if provider == "gemini":
            return self._validate_gemini()
        elif provider == "openrouter":
            return self._validate_openrouter()
        elif provider == "ollama":
            return self._validate_ollama()
        else:
            self.errors.append("❌ Ningún proveedor de IA configurado")
            return False
    
    def merge_with_defaults(self):
        """Fusiona la configuración con valores por defecto."""
        for key, default_value in DEFAULT_CONFIG.items():
            if key not in self.config:
                self.config[key] = default_value
                logger.debug(f"ℹ️  Campo '{key}' ausente, usando valor por defecto")
    
    def save_config(self) -> bool:
        """Guarda la configuración actualizada."""
        try:
            os.makedirs(self.config_path.parent, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            logger.info(f"✅ Configuración guardada: {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"❌ Error guardando configuración: {e}")
            return False
    
    def validate(self) -> Tuple[bool, Dict]:
        """
        Ejecuta todas las validaciones.
        
        Returns:
            Tuple[bool, Dict]: (éxito, resultado_detallado)
        """
        logger.info("=" * 70)
        logger.info("🔍 INICIANDO VALIDACIÓN DE CONFIGURACIÓN DE JARVIS")
        logger.info("=" * 70)
        
        # Paso 1: Cargar configuración
        if not self.load_config():
            return False, {
                "success": False,
                "errors": self.errors,
                "warnings": self.warnings,
                "config": self.config
            }
        
        # Paso 2: Fusionar con valores por defecto
        self.merge_with_defaults()
        
        # Paso 3: Ejecutar todas las validaciones
        validations = [
            ("Proveedor de IA", self.validate_ai_provider),
            ("Ruta de Chrome", self.validate_chrome_path),
            ("Timezone", self.validate_timezone),
            ("Dispositivos de Audio", self.validate_audio_devices),
        ]
        
        for name, validator in validations:
            logger.info(f"\n📋 Validando: {name}...")
            try:
                validator()
            except Exception as e:
                logger.error(f"❌ Error en validación de {name}: {e}")
                self.errors.append(f"Error validando {name}: {str(e)}")
        
        # Paso 4: Guardar configuración actualizada
        self.save_config()
        
        # Resumen
        success = len(self.errors) == 0
        
        logger.info("\n" + "=" * 70)
        if success:
            logger.info("✅ VALIDACIÓN COMPLETADA EXITOSAMENTE")
        else:
            logger.error("❌ VALIDACIÓN FALLIDA")
        logger.info("=" * 70)
        
        if self.warnings:
            logger.warning(f"\n⚠️  ADVERTENCIAS ({len(self.warnings)}):")
            for warning in self.warnings:
                logger.warning(f"  {warning}")
        
        if self.errors:
            logger.error(f"\n❌ ERRORES ({len(self.errors)}):")
            for error in self.errors:
                logger.error(f"  {error}")
        
        return success, {
            "success": success,
            "errors": self.errors,
            "warnings": self.warnings,
            "config": self.config
        }


# ─────────────────────────────────────────────────────────────────────────────
# INTERFAZ INTERACTIVA
# ─────────────────────────────────────────────────────────────────────────────

def interactive_config_wizard():
    """Asistente interactivo para configurar JARVIS."""
    logger.info("\n🧙 ASISTENTE DE CONFIGURACIÓN INTERACTIVA")
    logger.info("=" * 70)
    
    config = DEFAULT_CONFIG.copy()
    config_path = Path("config/api_keys.json")
    
    print("\n¿Cuál es tu proveedor de IA preferido?")
    print(" [1] Gemini (Google - Requiere API Key)")
    print(" [2] OpenRouter (Compatible con múltiples modelos)")
    print(" [3] Ollama (Local - Sin conexión a internet)")
    print(" [4] Saltear configuración por ahora")
    
    choice = input("\nSelecciona (1-4): ").strip()
    
    if choice == "1":
        config["ai_provider"] = "gemini"
        api_key = input("Ingresa tu GEMINI_API_KEY: ").strip()
        if api_key:
            config["gemini_api_key"] = api_key
            logger.info("✅ Gemini API Key configurada")
    
    elif choice == "2":
        config["ai_provider"] = "openrouter"
        api_key = input("Ingresa tu OPENROUTER_API_KEY: ").strip()
        if api_key:
            config["openrouter_api_key"] = api_key
            logger.info("✅ OpenRouter API Key configurada")
    
    elif choice == "3":
        config["ai_provider"] = "ollama"
        url = input("URL de Ollama [http://127.0.0.1:11434]: ").strip() or "http://127.0.0.1:11434"
        config["ollama_url"] = url
        model = input("Modelo de Ollama [llama3]: ").strip() or "llama3"
        config["ollama_model"] = model
        logger.info(f"✅ Ollama configurado: {url} ({model})")
    
    # Guardar configuración
    os.makedirs(config_path.parent, exist_ok=True)
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    
    logger.info(f"✅ Configuración guardada en: {config_path}")
    
    return config


# ─────────────────────────────────────────────────────────────────────────────
# PUNTO DE ENTRADA PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

def validate_jarvis_config(interactive: bool = False) -> Tuple[bool, Dict]:
    """
    Valida la configuración de JARVIS antes de iniciarlo.
    
    Args:
        interactive: Si True, muestra asistente interactivo si hay errores
    
    Returns:
        Tuple[bool, Dict]: (éxito, resultado)
    """
    validator = ConfigValidator()
    success, result = validator.validate()
    
    if not success and interactive:
        print("\n" + "=" * 70)
        print("❌ Hay problemas con la configuración.")
        print("=" * 70)
        
        fix = input("\n¿Ejecutar asistente de configuración? (s/n): ").strip().lower()
        if fix == 's':
            interactive_config_wizard()
            # Re-validar después de configurar
            validator = ConfigValidator()
            success, result = validator.validate()
    
    return success, result


if __name__ == "__main__":
    # Ejecutar validación
    success, result = validate_jarvis_config(interactive=True)
    
    if not success:
        logger.error("❌ Por favor, corrige los errores de configuración antes de iniciar JARVIS.")
        sys.exit(1)
    else:
        logger.info("✅ Configuración validada correctamente. JARVIS está listo para iniciar.")
        sys.exit(0)
